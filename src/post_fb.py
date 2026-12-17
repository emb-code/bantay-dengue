"""Publish social/posts/<date>.md (text in its code block + first card image) to the Bantay Dengue Facebook page.

    python3 src/post_fb.py [YYYY-MM-DD] [--dry-run]     # default: the newest draft

Run by .github/workflows/facebook.yml. Needs FB_PAGE_TOKEN (a Page access token) in the environment; never commit it.
Refuses to post if the token is not for the Bantay Dengue page, if it cannot read recent posts, or if that day's update is already there.
"""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
API = "https://graph.facebook.com/"
args = [a for a in sys.argv[1:] if a and a != "--dry-run"]
day = args[0] if args else max(f[:-3] for f in os.listdir(P("social", "posts")) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", f))
if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day): sys.exit("date must be YYYY-MM-DD")
doc = open(P("social", "posts", day + ".md")).read()
text = re.search(r"```\n(.*?)\n```", doc, re.S)[1].strip()
path = re.search(r"https://bantaydengue\.com/((?:[a-z0-9-]+/)?card\.png)", doc)[1]
card = P("public", path)
print(text, "\n\ncard:", path, os.path.getsize(card), "bytes")
if "--dry-run" in sys.argv: sys.exit()
token = os.environ.get("FB_PAGE_TOKEN", "").strip()
if not token:
    print("::warning::FB_PAGE_TOKEN is not set, nothing was posted"); sys.exit()


def call(path, data=None, ctype=None):
    h = {"Authorization": "Bearer " + token}
    if ctype: h["Content-Type"] = ctype
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(API + path, data=data, headers=h), timeout=60))
    except urllib.error.HTTPError as e:
        sys.exit(f"Facebook error {e.code}: {e.read().decode(errors='replace')[:500]}")


me = call("me?fields=id,name")
if "bantay dengue" not in me["name"].lower(): sys.exit(f"token belongs to \"{me['name']}\", not the Bantay Dengue page")
head = text.splitlines()[0]
if any((p.get("message") or "").startswith(head) for p in call(f"{me['id']}/feed?fields=message&limit=25")["data"]):
    print(f'already posted: "{head}"'); sys.exit()
b = uuid.uuid4().hex
body = (f'--{b}\r\nContent-Disposition: form-data; name="message"\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n{text}\r\n'
        f'--{b}\r\nContent-Disposition: form-data; name="source"; filename="card.png"\r\nContent-Type: image/png\r\n\r\n').encode() \
    + open(card, "rb").read() + f"\r\n--{b}--\r\n".encode()
r = call(f"{me['id']}/photos", body, f"multipart/form-data; boundary={b}")
print("posted: https://www.facebook.com/" + str(r.get("post_id") or r["id"]))
