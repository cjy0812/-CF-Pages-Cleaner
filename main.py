import asyncio
import httpx


# =========================
# 用户输入
# =========================

api_token = input("Cloudflare API Token: ").strip()
account_id = input("Account ID: ").strip()
project_name = input("Pages 项目名: ").strip()

delete_production = (
    input("是否删除 production 部署? (y/N): ")
    .strip()
    .lower()
    == "y"
)

workers = input("并发数(默认5): ").strip()

try:
    workers = max(1, min(int(workers), 10))
except:
    workers = 5


# =========================
# 请求头
# =========================

headers = {
    "Authorization": f"Bearer {api_token}",
    "Content-Type": "application/json"
}


# =========================
# 获取 deployment
# =========================

async def get_deployments(client):

    url = (
        f"https://api.cloudflare.com/client/v4/"
        f"accounts/{account_id}/pages/projects/"
        f"{project_name}/deployments"
    )

    r = await client.get(
        url,
        headers=headers,
        timeout=30
    )

    data = r.json()

    print("\n===== API 返回 =====")
    print(data)
    print("====================\n")

    if not data.get("success"):
        print("获取 deployment 失败")
        return []

    return data.get("result", [])


# =========================
# 删除 deployment
# =========================

sem = asyncio.Semaphore(workers)


async def delete_deployment(client, deployment):

    async with sem:

        deployment_id = deployment.get("id")
        environment = deployment.get("environment")

        if not deployment_id:
            return "[SKIP] deployment 无 id"

        if (
            environment == "production"
            and not delete_production
        ):
            return f"[SKIP] production {deployment_id}"

        url = (
            f"https://api.cloudflare.com/client/v4/"
            f"accounts/{account_id}/pages/projects/"
            f"{project_name}/deployments/{deployment_id}"
        )

        try:

            r = await client.delete(
                url,
                headers=headers,
                timeout=30
            )

            data = r.json()

            if data.get("success"):
                return f"[OK] {deployment_id}"

            return (
                f"[FAIL] {deployment_id}\n"
                f"{data}"
            )

        except Exception as e:
            return (
                f"[ERROR] {deployment_id}\n"
                f"{e}"
            )


# =========================
# 主逻辑
# =========================

async def main():

    async with httpx.AsyncClient() as client:

        print("\n正在获取 deployment 列表...\n")

        deployments = await get_deployments(client)

        if not deployments:
            print("没有 deployment")
            return

        print(f"\n共找到 {len(deployments)} 个 deployment")
        print(f"并发数: {workers}\n")

        tasks = [
            delete_deployment(client, d)
            for d in deployments
        ]

        results = await asyncio.gather(*tasks)

        success = 0
        fail = 0
        skip = 0

        print("\n========================\n")

        for r in results:

            print(r)

            if r.startswith("[OK]"):
                success += 1
            elif r.startswith("[SKIP]"):
                skip += 1
            else:
                fail += 1

        print("\n========================")
        print("完成")
        print(f"成功: {success}")
        print(f"跳过: {skip}")
        print(f"失败: {fail}")
        print("========================")


# =========================

asyncio.run(main())