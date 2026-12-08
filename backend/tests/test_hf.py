import httpx

token = None
for line in open("../.env", encoding="utf-8"):
    if line.startswith("HF_TOKEN="):
        token = line.strip().split("=", 1)[1].strip().strip('"')
print("token found:", bool(token))

urls = [
    "https://router.huggingface.co/hf-inference/models/sentence-transformers/all-MiniLM-L6-v2/pipeline/feature-extraction",
    "https://api-inference.huggingface.co/pipeline/feature-extraction/sentence-transformers/all-MiniLM-L6-v2",
]
for u in urls:
    r = httpx.post(u, headers={"Authorization": f"Bearer {token}"}, json={"inputs": "test"}, timeout=60)
    print(u.split("/")[2], r.status_code, r.text[:150])