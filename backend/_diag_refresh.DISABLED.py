import json, requests
from dotenv import dotenv_values

env = dotenv_values(r"C:\Dev\MCP2\env\aps_3leg.env")
cid = env.get("APS_CLIENT_ID") or env.get("CLIENT_ID")
csec = env.get("APS_CLIENT_SECRET") or env.get("CLIENT_SECRET")

tok = json.load(open(r"C:\Dev\MCP2\outputs\aps_3leg.refresh_token.json","r",encoding="utf-8"))
rt = tok.get("refresh_token") or tok.get("refreshToken")

print("have_client_id:", bool(cid))
print("have_client_secret:", bool(csec))
print("refresh_token_len:", len(rt) if rt else None)

r = requests.post(
  "https://developer.api.autodesk.com/authentication/v2/token",
  data={"grant_type":"refresh_token","refresh_token":rt,"client_id":cid,"client_secret":csec},
  timeout=30
)

print("status:", r.status_code)
print("body:", r.text[:600])
