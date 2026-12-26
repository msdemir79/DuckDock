import re, sys
src = open("duckdock.py", encoding="utf-8").read()
m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', src)
sys.exit("APP_VERSION bulunamadi") if not m else print(m.group(1))
