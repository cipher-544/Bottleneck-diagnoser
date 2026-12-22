import tomllib, requests
from pathlib import Path

p = Path(".streamlit/secrets.toml")
print("secrets file found:", p.exists())
key = tomllib.load(open(p, "rb")).get("NVIDIA_API_KEY") if p.exists() else None
print("key found:", bool(key))

if key:
    r = requests.post(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": "nvidia/nemotron-3.5-lightning-30b-a3b", "max_tokens": 20,
              "messages": [{"role": "user", "content": "Say hi"}]},
        timeout=40,
    )
    print("status:", r.status_code)
    print(r.text[:300])
