import httpx

BASE_URL = "http://127.0.0.1:8000/api/v1/analytics"

ENDPOINTS = [
    "summary",
    "cost-by-model",
    "cost-by-provider",
    "daily-usage",
    "token-distribution",
    "latency",
]


def main():
    passed = 0

    with httpx.Client(timeout=30) as client:
        for endpoint in ENDPOINTS:
            response = client.get(
                f"{BASE_URL}/{endpoint}",
                params={"days": 30},
            )

            if response.status_code == 200:
                print(f"PASS: {endpoint}")
                print(response.json())
                passed += 1
            else:
                print(f"FAIL: {endpoint}")
                print(response.status_code)
                print(response.text)

            print("-" * 50)

    print(f"\nPassed: {passed}/{len(ENDPOINTS)}")

    if passed != len(ENDPOINTS):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
