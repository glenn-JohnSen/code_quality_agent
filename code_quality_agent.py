import os
import subprocess
from github import Github
import openai
from dotenv import load_dotenv

# ---------- 加载配置 ----------
load_dotenv("config.env")

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
REPO_NAME = os.getenv("REPO_NAME")
PR_NUMBER = int(os.getenv("PR_NUMBER", "1"))

openai.api_key = OPENAI_API_KEY

# ---------- 获取 PR 文件 ----------
def get_pr_files(repo_name, pr_number):
    g = Github(GITHUB_TOKEN)
    repo = g.get_repo(repo_name)
    pr = repo.get_pull(pr_number)
    files_content = {}
    for f in pr.get_files():
        if f.filename.endswith(".py"):
            file_content = repo.get_contents(f.filename, ref=pr.head.ref)
            files_content[f.filename] = file_content.decoded_content.decode("utf-8")
    return files_content

# ---------- AI 生成代码审查 ----------
def generate_code_review(files_content):
    review_results = {}
    for fname, content in files_content.items():
        prompt = f"请帮我审查以下 Python 代码，提出重构建议和潜在 bug:\n\n{content}"
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )
        review_results[fname] = response['choices'][0]['message']['content']
    return review_results

# ---------- 运行单元测试 ----------
def run_tests():
    print("开始执行单元测试...")
    result = subprocess.run(["pytest", "--maxfail=1", "--disable-warnings", "-q"], capture_output=True, text=True)
    print(result.stdout)
    print(result.stderr)
    return result.returncode == 0

# ---------- 主函数 ----------
if __name__ == "__main__":
    print("==== 获取 PR 代码 ====")
    files = get_pr_files(REPO_NAME, PR_NUMBER)
    print(f"共 {len(files)} 个 Python 文件")
    
    print("\n==== AI 生成代码审查 ====")
    reviews = generate_code_review(files)
    for fname, review in reviews.items():
        print(f"--- {fname} 优化建议 ---\n{review}\n")
    
    print("\n==== 执行单元测试 ====")
    tests_ok = run_tests()
    if tests_ok:
        print("所有单元测试通过 ✅")
    else:
        print("单元测试存在失败 ❌")
    
    print("\n==== 完成 ====")
