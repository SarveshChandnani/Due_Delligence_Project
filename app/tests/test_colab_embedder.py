import requests

url = "https://tapeless-defiance-muzzle.ngrok-free.dev/embed"

files = [
    (
        "files",
        (
            "page1.png",
            open("app/tests/test_output/zepto_collection/page1.png", "rb"),
            "image/png"
        )
    )
]

response = requests.post(
    url,
    files=files
)

print(response.status_code)
print(response.json().keys())