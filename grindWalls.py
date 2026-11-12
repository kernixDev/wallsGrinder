import random
from rapidocr_onnxruntime import RapidOCR
import pyautogui as p
import time
from PIL import ImageGrab
import ctypes
import cv2
import numpy as np
import re

ocr = RapidOCR(providers=["CUDAExecutionProvider"])

buildersBbox = (1649, 794, 1676, 818)
elixirBbox = (163, 230, 312, 259)
goldBbox = (163, 173, 318, 206)
buildingsBbox = (1448, 113, 1529, 930)
template = cv2.imread(
    "wallTemplate.png",
    cv2.IMREAD_GRAYSCALE
)

white = (255, 255, 255)

pixelScans = {
    "attack": {"pos": (156, 981), "color": white},
    "endAttack": {"pos": (202, 776), "color": white}, 
    "returnHome": {"pos": (936, 905), "color": white},
    "connectionLost": {"pos": (558, 622), "color": (209, 228, 255)},
    "starBonus": {"pos": (981, 865), "color": (215, 245, 121)},
    "otherDevice": {"pos": (570, 687), "color": (193, 211, 236)}
}

startAttackCoords = [
    (155, 982),
    (366, 749),
    (1613, 920)
]

resources = {
    "gold": (570, 854),
    "elixir": (763, 856)
    }

buildButton = (1703, 980)
buildFilter = (1397, 68)
upgradeMore = (955, 724)

troopx, troopy = 292, 931

troopsSpawnCoords = [
    (453, 363),
    (279, 488),
    (293, 688),
    (473, 823),
    (1443, 771),
    (1621, 661),
    (1547, 412),
    (1315, 287),
    (842, 51),
    (717, 136),
    (572, 246),
    (348, 403),
    (364, 653),
    (605, 831),
    (1265, 843),
    (1514, 666)
]

attacking = False

wallsresourceCoords1080 = {
    "gold": (1052, 752),
    "elixir": (1247, 749)
}

def scrollDown(n: int) -> None:
    """
        Scrolls down n amounts of time every .5 seconds
        Params:
            n: integer
    """
    for _ in range(n):
        ctypes.windll.user32.mouse_event(0x0800, 0, 0, -120, 0)
        time.sleep(0.5)

def findWalls() -> None:
    """
        Checks if user is attacking and checks if user has ~80% resources.
    """
    if not attacking:
        goldColor = p.pixel(1525, 89)
        elixirColor = p.pixel(1525, 156)

        if goldColor == (242, 217, 101) or elixirColor == (217, 118, 217):
            buildersImg = ImageGrab.grab(bbox=buildersBbox)
            buildersResult, _ = ocr(buildersImg, use_det=False, use_cls=False)

            # Should add a check for goblin builder here
            if buildersResult[0][0] in ['1', '2', '3', '4', '5', '6']:
                for resource in resources:
                    GrabWallsInMenu(resource)

            startAttack()

def GrabWallsInMenu(resource: str) -> None:
    """
        Finds walls in the buildings overview menu
        Params:
            resource: string ('gold' or 'elixir')
    """
    wallsFound = False
    counter = 0
    if p.pixel(*buildButton) == white:
        p.click(*buildButton)

        # Filters buildings by minimum cost --> lower level walls get upgraded first
        time.sleep(0.4)
        if p.pixel(*buildFilter) == (136, 126, 117):
            p.click(*buildFilter)
            p.click(1061, 663)
            p.click(1630, 499)

        p.moveTo(1615, 489)
        while not wallsFound and counter != 8:
            scrollDown(1)
            counter += 1
            img = ImageGrab.grab(bbox=buildingsBbox)
            img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)

            result = cv2.matchTemplate(
                img,
                template,
                cv2.TM_CCOEFF_NORMED
            )

            _, confidence, _, location = cv2.minMaxLoc(result)

            if confidence >= 0.80:
                wallsFound = True
                h, w = template.shape

                x = buildingsBbox[0] + location[0] + w // 2
                y = buildingsBbox[1] + location[1] + h // 2

                p.click(x, y)

        if wallsFound:
            upgradeWalls(resource)

def upgradeWalls(resource: str) -> None:
    """
        Upgrades walls the maximum amount of time it can afford to, then resets the camera zoom
    """
    if p.pixel(*upgradeMore) == white:
        p.click(*upgradeMore)

    resourcePixel = resources[resource]
    counter = 0 
    time.sleep(0.2)
    while p.pixel(*resourcePixel) == white and counter != 20:
        counter += 1
        p.click(911, 725) # Add +1 wall button
        time.sleep(0.1)

    # If loop above did not end because of timeout OR if "add +1 wall" button is red (meaning your resources are full)
    if counter != 20 or p.pixel(902, 785) == (255, 136, 127):
        p.click(*resourcePixel)
        time.sleep(0.2)
        if p.pixel(1141, 677) == white:
            p.click(1147, 677)

            #
            # Add confirming upgrade here
            #

    time.sleep(1)
    p.click(1727, 434)
    # Move away from walls and dezoom in order to attack properly
    p.click(1816, 71)
    p.moveTo(1920//2, 1080//2)
    p.keyDown('ctrl')
    scrollDown(5)
    p.keyUp('ctrl')
    p.click(866, 1007)

def startAttack() -> None:
    """
        Navigates through the Start Attack menu, in order to start seeking bases
    """
    p.click(1920//2, 1080//2)
    for i in range(len(startAttackCoords)):
        time.sleep(0.25)
        p.click(*startAttackCoords[i]) if p.pixel(*startAttackCoords[i]) == white else print(f"Button {i+1} failed in function startAttack()")

def findTarget(attacking: bool) -> bool:
    """
        Compares base's resources to a set minimum value, attacks if resources are higher or equal to the desired amount
        Params: 
            attacking: boolean
    """
    if not attacking:
        gold, elixir = scanResources()

        if int(gold) >= 600000 and int(elixir) >= 600000:
            spawnTroops()
            return True

        else:
            if p.pixel(1661, 724) == (255, 203, 76):
                p.click(1661, 724)

    return attacking

def scanResources():
    """
        Scans base's resources amounts using RapidOCR and set bboxes
    """

    goldImg = ImageGrab.grab(bbox=goldBbox)
    elixirImg = ImageGrab.grab(bbox=elixirBbox)


    goldResult, _ = ocr(goldImg, use_det=False, use_cls=False)
    elixirResult, _ = ocr(elixirImg, use_det=False, use_cls=False)

    gold = ""
    elixir = ""

    if goldResult:
        gold = re.sub(r"[^0-9]", "", goldResult[0][0])

    if elixirResult:
        elixir = re.sub(r"[^0-9]", "", elixirResult[0][0])

    print("Gold:", gold)
    print("Elixir:", elixir)

    return gold or "0", elixir or "0"

def spawnTroops() -> None:
    """
        Spawns troops all around base, using set spawns + a random humanization pattern to avoid bot detection
    """
    p.click(troopx, troopy)
    for _ in range(9):

        if disconnectCheck():
            break

        for coord in troopsSpawnCoords:
            p.click(coord[0] + random.randint(1, 30), coord[1] + random.randint(1, 30))

def disconnectCheck() -> bool:
    """
        Returns whether the 'connection lost' pop up is on the screen
    """
    x, y = pixelScans["connectionLost"]["pos"]
    return p.pixel(x, y) == pixelScans["connectionLost"]["color"]


while True:
    time.sleep(0.1)

    for name, data in pixelScans.items():
        color = p.pixel(*data["pos"])
        if color == data["color"]:
            if name == "attack" and p.pixel(660, 575) != (255, 245, 175):
                startAttack()

            elif name == "endAttack":
                attacking = findTarget(attacking)

            elif name == "returnHome": 
                p.click(data["pos"])
                attacking = False

            elif name == "connectionLost":
                p.click(data["pos"])

            elif name == "starBonus":
                p.click(data["pos"])

            elif name == "otherDevice":
                attacking = False
                print('Other device logged in. Sleeping for 5 minutes...')
                time.sleep(300)
                p.click(data["pos"])

