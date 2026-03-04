#!/usr/bin/env python3
"""
AI Native 工作流 MVP - 测试运行脚本
运行所有单元测试和集成测试
"""
import sys
import subprocess
from pathlib import Path

def run_tests():
    """运行测试"""
    project_root = Path(__file__).parent.parent
    tests_dir = project_root / "tests"
    
    print("=" * 80)
    print("AI Native 工作流 MVP - 测试套件")
    print("=" * 80)
    print()
    
    # 安装测试依赖
    print("📦 检查测试依赖...")
    try:
        subprocess.run(
            ["pip", "install", "-q", "pytest", "pytest-cov", "pytest-asyncio", "pytest-mock"],
            check=True
        )
        print("✅ 测试依赖已安装")
    except subprocess.CalledProcessError:
        print("❌ 安装测试依赖失败")
        return 1
    
    print()
    
    # 运行测试
    print("🧪 运行测试...")
    print("-" * 80)
    
    cmd = [
        "pytest",
        str(tests_dir),
        "-v",
        "--tb=short",
        "--cov=.",
        "--cov-report=term-missing",
        "--cov-report=html",
        "--cov-fail-under=50"
    ]
    
    result = subprocess.run(cmd, cwd=str(project_root))
    
    print()
    print("=" * 80)
    
    if result.returncode == 0:
        print("✅ 所有测试通过！")
        print()
        print("📊 测试覆盖率报告:")
        print(f"  - HTML: {project_root / 'htmlcov' / 'index.html'}")
        print(f"  - 终端: 查看上方输出")
    else:
        print("❌ 部分测试失败")
        print("请检查上方输出了解详细信息")
    
    print("=" * 80)
    
    return result.returncode


def run_specific_test(test_file):
    """运行特定测试文件"""
    project_root = Path(__file__).parent.parent
    tests_dir = project_root / "tests"
    test_path = tests_dir / test_file
    
    if not test_path.exists():
        print(f"❌ 测试文件不存在: {test_file}")
        return 1
    
    print(f"🧪 运行测试: {test_file}")
    print("-" * 80)
    
    cmd = ["pytest", str(test_path), "-v", "--tb=short"]
    result = subprocess.run(cmd)
    
    return result.returncode


def show_coverage():
    """显示测试覆盖率"""
    project_root = Path(__file__).parent.parent
    
    print("📊 生成测试覆盖率报告...")
    
    cmd = [
        "pytest",
        "--cov=.",
        "--cov-report=term-missing",
        "--cov-report=html",
        "--no-cov-on-fail"
    ]
    
    subprocess.run(cmd, cwd=str(project_root))
    
    print()
    print(f"HTML 报告: {project_root / 'htmlcov' / 'index.html'}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--coverage" or sys.argv[1] == "-c":
            show_coverage()
        elif sys.argv[1] == "--help" or sys.argv[1] == "-h":
            print("用法:")
            print("  python run_tests.py           # 运行所有测试")
            print("  python run_tests.py <file>    # 运行特定测试文件")
            print("  python run_tests.py --coverage # 显示测试覆盖率")
            print("  python run_tests.py --help     # 显示帮助")
        else:
            sys.exit(run_specific_test(sys.argv[1]))
    else:
        sys.exit(run_tests())
