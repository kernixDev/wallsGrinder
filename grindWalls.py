import random
from rapidocr_onnxruntime import RapidOCR
import pyautogui as p
import time
from PIL import ImageGrab
import ctypes
import cv2
import numpy as np
import re
import json
import requests
from events import rewardsSelection

ocr = RapidOCR(providers=["CUDAExecutionProvider"])

requirement = 800_000
timeout = 27
attacksCount = 0
totalWalls = 0
sessionStart = time.time()

buildersBbox = (1649, 794, 1676, 818)
elixirBbox = (163, 230, 312, 259)
goldBbox = (163, 173, 318, 206)
buildingsBbox = (1448, 113, 1529, 930)
template = cv2.imread(
    "wallTemplate.png",
    cv2.IMREAD_GRAYSCALE
)

with open("webhook.json", "r") as f:
    data = json.load(f)
    webhookUrl = data[0]["webhookUrl"]

white = (255, 255, 255)

pixelScans = {
    "attack": {"pos": (156, 981), "color": white},
    "endAttack": {"pos": (202, 776), "color": white}, 
    "returnHome": {"pos": (936, 905), "color": white},
    "connectionLost": {"pos": (605, 618), "color": (137, 151, 169)},
    "starBonus": {"pos": (954, 817), "color": white},
    "otherDevice": {"pos": (569, 616), "color": (193, 212, 237)},
    "clanCapital": {"pos": (858, 104), "color": (251, 118, 98)},
    "magicSnack": {"pos": (1070, 868), "color": (189, 148, 44)},
    "magicSnackContinue": {"pos": (907, 889), "color": white},
    "unlockFromStart": {"pos": (1411, 947), "color": (128, 128, 114)}
}

# Adding event coord:
rewardsSelection = rewardsSelection()


startAttackCoords = [
    (155, 982),
    (366, 749),
    (1613, 920)
]

# Resources coords may be offset if walls arent in a row,
# just make sure you're using a base where all of your
# walls are all in a row together

resources = {
    "gold": (1138, 752),
    "elixir": (1332, 752)
    }

buildButton = (1703, 980)
buildFilter = (1449, 67)
upgradeMore = (975, 850)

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
searching = False

wallsresourceCoords1080 = {
    "gold": (1052, 752),
    "elixir": (1247, 749)
}

def printLog(*args):
    print(*args)
    message = [i for i in args]
    data = {
        "content": " ".join(message)
    }
    try:
        requests.post(webhookUrl, json=data)
    except Exception as e:
        print(f"met exception {e} in printLog({message})")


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


def GrabWallsInMenu(resource: str, ) -> None:
    """
        Finds walls in the buildings overview menu
        Params:
            resource: string ('gold' or 'elixir'),
    """
    wallsFound = False
    counter = 0
    if p.pixel(*buildButton) == white:
        p.click(*buildButton)

        # Filters buildings by minimum cost --> lower level walls get upgraded first
        time.sleep(0.4)
        if p.pixel(*buildFilter) == (136, 125, 116):
            p.click(*buildFilter)
            p.click(813, 665)
            p.click(1630, 499)

        p.moveTo(1615, 489)
        while not wallsFound and counter != 12:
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
        Params:
            resource: str,
    """
    global totalWalls

    if p.pixel(1817, 72) == (248, 248, 251):
        p.click(1817, 72)

    time.sleep(0.2)

    if p.pixel(*upgradeMore) == white:
        p.click(*upgradeMore)

    resourcePixel = resources[resource]
    counter = 0 
    time.sleep(0.2)
    print(p.pixel(*resourcePixel))

    while p.pixel(*resourcePixel) == white and counter != 20:
        print("WENT INTO THE LOOP")
        counter += 1
        p.click(977, 861) # Add +1 wall button
        print("upg more: ", p.pixel(977, 861))
        if p.pixel(977, 861) != white:
            break
        time.sleep(0.1)
        
    # If loop above did not end because of timeout OR if "add +1 wall" button is red (meaning your resources are full)
    if (counter != 20 or p.pixel(902, 785) == (255, 136, 127)) and counter != 0:
        p.click(527, 768) # Remove -1 wall button
        p.click(*resourcePixel)
        totalWalls += counter - 1
        if totalWalls == 0:
            totalWalls = 1
        time.sleep(0.2)
        
        if p.pixel(1141, 677) == white:
            p.click(1147, 677)
            duration = int(time.time() - sessionStart)
            printLog(f"Upgraded {totalWalls} walls this session\nAveraging a total of 1 wall per {duration // totalWalls}s")


    time.sleep(1)
    # Move away from walls and dezoom in order to attack properly
    p.click(1830, 53)
    p.moveTo(1920//2, 1080//2)
    p.keyDown('ctrl')
    scrollDown(5)
    p.keyUp('ctrl')
    p.click(1830, 53)


def startAttack() -> None:
    """
        Navigates through the Start Attack menu, in order to start seeking bases
    """
    global attacksCount
    p.click(1920//2, 1080//2)
    found = False
    iteration = 0
    while not found and iteration < 5:
        for i in range(len(startAttackCoords)):
            time.sleep(0.25)
            if p.pixel(*startAttackCoords[i]) == white and i == 2:
                found = True
            p.click(*startAttackCoords[i]) if p.pixel(*startAttackCoords[i]) == white else None
        iteration += 1

    attacksCount += 1
    time.sleep(0.5)
    duration = int(time.time() - sessionStart)
    printLog(f"Attacked {attacksCount} bases this session\nSession has been running for {duration // (60 * 60):02d}:{duration // 60 % 60:02d}:{duration % 60:02d}")


def findTarget(attacking: bool) -> bool:
    """
        Compares base's resources to a set minimum value, attacks if resources are higher or equal to the desired amount
    """
    if not attacking:
        gold, elixir = scanResources()

        if int(gold) >= requirement and int(elixir) >= requirement:
            spawnTroops()

            return False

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

    # Not printLog because this would spam the webhook unnecessarily
    print(f"Gold: {gold}\nElixir: {elixir}")

    return gold or "0", elixir or "0"


def spawnTroops() -> None:
    """
        Spawns troops all around base, using set spawns + a random humanization pattern to avoid bot detection
    """
    global attacking, searching

    start = time.time()
    stop = False

    p.click(troopx, troopy)

    for _ in range(5):

        if disconnectCheck():
            attacking = False
            break

        for coord in troopsSpawnCoords:
            p.click(
                coord[0] + random.randint(1, 30),
                coord[1] + random.randint(1, 30)
            )

    while not stop:

        # Pick best reward
        for choice in rewardsSelection:
            choiceData = rewardsSelection[choice]
            if p.pixel(*choiceData["pos"]) == choiceData["color"]:
                p.click(*choiceData["pos"])

        # Game over screen
        if p.pixel(936, 905) == white:
            stop = True

        # Got one star
        elif p.pixel(1582, 781) == (218, 224, 236):
            printLog('Stopped attack due to getting a star')
            stop = True

            p.click(202, 776)
            p.click(1129, 672)

        # Timeout
        elif time.time() - start > timeout:
            printLog(f'Stopped attack due to timeout ({timeout}s)')
            stop = True

            p.click(202, 776)
            p.click(1129, 672)


    attacking = False
    searching = False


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

            if name == "attack" and not searching:
                searching = True
                findWalls()
                startAttack()
                time.sleep(0.4)

            elif name == "endAttack":
                attacking = findTarget(attacking)

            elif name == "returnHome":
                p.click(data["pos"])
                attacking = False
                searching = False

            elif name == "connectionLost":
                p.click(data["pos"])
                attacking = False
                searching = False

            elif name == "starBonus":
                p.click(data["pos"])

            elif name == "otherDevice":
                attacking = False
                searching = False
                printLog('Other device logged in. Sleeping for 5 minutes...')
                time.sleep(300)
                p.click(data["pos"])

            elif name == "clanCapital":
                p.click(182, 945)
                printLog("Exited clan capital")