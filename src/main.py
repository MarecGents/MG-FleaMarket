from concurrent.futures import ThreadPoolExecutor
from method import FileControl
from method import HttpControl
from method import MGDate
from method import PathControl
from method import GitControl
import static_value

# """pyinstaller -F --onefile --noconsole --distpath .\Build\dist --workpath .\Build\build src/main.py"""
# """D:\Tools\Environment\Python\Python311\python.exe -m PyInstaller -F --onefile --noconsole --distpath .\Build\dist --workpath .\Build\build src/main.py"""
# """git commit -a -m "update $(Get-Date -Format 'yyyy.MM.dd')";git push;"""

#HTTP request value
# HTTP_PATH = "https://api.tarkov.dev/graphql"
HTTP_PATH = "https://json.tarkov.dev/regular/items"
PVE_PATH = "https://json.tarkov.dev/pve/items"
SEASON_PATH = "https://json.tarkov.dev/pvp-season/items"
HEADERS = {
	"Content-Type": "application/json",
	"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0"
}
BODY = {
	"query": "query{\n  items(lang:zh){\n    id\n    name\n    shortName\n    basePrice\n    avg24hPrice    \n    low24hPrice\n    high24hPrice\n  }\n}"
}

FLAGS = ["pvp", "pve", "season"]

#path value
EXE_PATH = PathControl.getAppRootPath()
GIT_PWSH_PATH = EXE_PATH
APP_ROOT_PATH = EXE_PATH

_path = PathControl()
_http = HttpControl()
_file = FileControl()
_date = MGDate()
_git = GitControl()


def priceCreat(base_info, itemJson):
	pricesJson = {}
	for it in base_info:
		item = base_info[it]
		itemId = item["id"]
		if itemId not in itemJson:
			continue
		basePrice=0
		avg24hPrice=0
		low24hPrice=0
		high24hPrice=0
		if "basePrice" in item:
			basePrice = item["basePrice"]
			pass
		if "avg24hPrice" in item:
			avg24hPrice = item["avg24hPrice"]
			pass
		if "low24hPrice" in item:
			low24hPrice = item["low24hPrice"]
		else:
			low24hPrice = avg24hPrice
			pass
		if "high24hPrice" in item:
			high24hPrice = item["high24hPrice"]
		else:
			high24hPrice = avg24hPrice
			pass
		priceGet = {
			"base" : basePrice,
			"avg" : avg24hPrice,
			"low" : low24hPrice,
			"high" : high24hPrice
		}
		price = caculatePrice(priceGet)
		pricesJson[itemId] = int(price)
		pass
	return pricesJson

baseWeight = 0.1
def caculatePrice(priceGet):
	"""
	   计算加权价格 P
	   :param base_weight_full: 当四项全有时，basePrice 的权重（建议 0.1～0.2）
	   """

	# 情况1: 只有 base
	if priceGet["avg"] is None:
		return priceGet["base"]

	# 情况2: 有 base + avg24，但缺少 low/high
	if priceGet["low"] is None or priceGet["high"] is None:
		# 可自定义此场景的权重，例如 30% base + 70% avg
		return 0.15 * priceGet["base"] + 0.85 * priceGet["avg"]

	# 情况3: 四项全有
	y = baseWeight
	x = (1 - y) / (80 * y)

	avg_part = 9 * x * priceGet["avg"]
	range_part = x * (priceGet["low"] + priceGet["high"]) / 2.0
	return y * priceGet["base"] + 8 * y * (avg_part + range_part)

def priceJsonRebuild(priceJson, date):
	return {
		"date":date,
		"prices":priceJson
	}
	pass

def debugPrint(message):
	print(f"Debug --> {message}.\n")
	pass


def process(flag, itemJson):
	if flag == "pve":
		url = PVE_PATH
		PRICE = static_value.PRICE_PVE
		ITEMS_BASE_INFO = static_value.ITEMS_BASE_INFO_PVE
	elif flag == "season":
		url = SEASON_PATH
		PRICE = static_value.PRICE_SEASON
		ITEMS_BASE_INFO = static_value.ITEMS_BASE_INFO_SEASON
	else:
		url = HTTP_PATH
		PRICE = static_value.PRICE
		ITEMS_BASE_INFO = static_value.ITEMS_BASE_INFO
		pass

	baseInfo = (_http.getBaseInfoFromTarkovAPI_V2(url, HEADERS))["data"]["items"]
	if not baseInfo:
		raise RuntimeError(f"{flag}: empty baseInfo from {url}")
	debugPrint("baseInfo got")

	itemBaseInfo = {
		"date": _date.get_Date(),
		"items": baseInfo
	}

	ITEMS_BASE_INFO_PATH = _path.combineFolderPathWithRelativePath(APP_ROOT_PATH, ITEMS_BASE_INFO)
	PRICE_PATH = _path.combineFolderPathWithRelativePath(APP_ROOT_PATH, PRICE)

	_file.saveJsonFileByAbsolutePath(ITEMS_BASE_INFO_PATH, itemBaseInfo)

	priceJson = priceCreat(baseInfo, itemJson)
	priceJson = priceJsonRebuild(priceJson, _date.get_Date())

	if priceJson:
		debugPrint("priceJson got")
	_file.saveJsonFileByAbsolutePath(PRICE_PATH, priceJson)
	pass

if __name__ == "__main__":
	_git.gitPull(GIT_PWSH_PATH)

	ITEMS_PATH = _path.combineFolderPathWithRelativePath(APP_ROOT_PATH, static_value.ITEMS)
	itemJson = _file.getJsonFileByAbsolutePath(ITEMS_PATH)

	with ThreadPoolExecutor(max_workers=len(FLAGS), thread_name_prefix="process") as pool:
		tasks = {flag: pool.submit(process, flag, itemJson) for flag in FLAGS}
		pass

	failures = {}
	for flag in FLAGS:
		exc = tasks[flag].exception()
		if exc is not None:
			failures[flag] = exc
			pass
		pass

	if failures:
		for flag in failures:
			debugPrint(f"{flag} failed --> {failures[flag]!r}")
			pass
		raise SystemExit(1)
	else:
		_git.gitRefresh(GIT_PWSH_PATH, message=f"{_date.get_Date()} update")
		pass

	debugPrint("end")
	pass