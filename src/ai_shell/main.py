#!/usr/bin/env python3
"""将自然语言转换为 Linux 命令的 AI 助手"""

import os
import sys
import subprocess
from openai import OpenAI
import click


def get_command_from_ai(query: str) -> tuple[str, str]:
    """调用 Kimi API 将自然语言转换为命令"""
    
    api_key = os.environ.get("KIMI_API_KEY")
    if not api_key:
        print("错误: 请设置 KIMI_API_KEY 环境变量")
        print("export KIMI_API_KEY=your-api-key")
        sys.exit(1)
    
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.moonshot.cn/v1"
    )
    
    system_prompt = """你是一个 Linux 命令专家。用户会用自然语言描述他们想做的事情，你需要：

1. 给出最简洁、最常用的 Linux 命令
2. 提供简短的中文解释（不超过50字）
3. 如果命令有风险（如删除、修改系统文件），请标注警告

回复格式必须严格如下：
命令: <具体的命令>
解释: <中文解释>
"""
    
    try:
        response = client.chat.completions.create(
            model="moonshot-v1-8k",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query}
            ],
            temperature=0.3
        )
        
        content = response.choices[0].message.content.strip()
        
        # 解析回复
        cmd = ""
        explanation = ""
        
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("命令:"):
                cmd = line[3:].strip()
            elif line.startswith("解释:"):
                explanation = line[3:].strip()
        
        return cmd, explanation
        
    except Exception as e:
        print(f"API 调用失败: {e}")
        sys.exit(1)


def execute_command(cmd: str) -> bool:
    """执行命令并返回是否成功"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print("命令执行超时")
        return False
    except Exception as e:
        print(f"执行失败: {e}")
        return False


@click.command()
@click.argument("query", nargs=-1, required=True)
@click.option("--yes", "-y", is_flag=True, help="直接执行，不询问")
def main(query: tuple, yes: bool):
    """ai_shell - 将自然语言转换为 Linux 命令
    
    示例:
        ai 查找占用端口9000的程序
        ai 查看当前目录下最大的10个文件
        ai 查找最近7天内修改过的文件
    """
    query_text = " ".join(query)
    
    print(f"问题: {query_text}")
    print("正在思考...")
    print()
    
    cmd, explanation = get_command_from_ai(query_text)
    
    if not cmd:
        print("无法生成命令，请重试")
        sys.exit(1)
    
    print(f"命令: {cmd}")
    print(f"解释: {explanation}")
    print()
    
    if yes:
        print("执行中...")
        execute_command(cmd)
    else:
        response = input("是否执行? [y/N]: ").strip().lower()
        if response in ("y", "yes"):
            print("执行中...")
            execute_command(cmd)
        else:
            print("已取消")


if __name__ == "__main__":
    main()
