from flow import create_prps_generation_flow, create_initial_prompt_generation_flow, create_prompt_optimization_flow
import os

def main():
    shared = {
        "requirement": None,  # 用户需求
        "test_data": None,    # 测试数据
        "prps": None,         # 产品需求提示
        "variables": None,    # 自定义入参
        "initial_prompt": None,  # 初始提示词
        "final_initial_prompt": None,  # 最终初始提示词
        "prompt": None,       # 当前提示词
        "evaluation_results": None,  # 评估结果
        "iteration_count": 0,  # 迭代次数
        "optimization_iteration": 0,  # 初始提示词优化迭代次数
        "max_iterations": 2,   # 最大迭代次数
        "target_score": 4.0,   # 目标分数
        "final_prompt": None   # 最终提示词
    }
    # 检查workspace\prps.txt是否存在
    prps_file_path = r"workspace/prps.txt"
    if os.path.exists(prps_file_path):
        with open(prps_file_path, 'r', encoding='utf-8') as f:
            shared["prps"] = f.read()
        print(f"已加载现有PRPs文件: {prps_file_path}")
    
    # 设置输入数据
    shared["requirement"] = r"workspace/temp_requirement.txt"
    shared["test_data"] = r"workspace/temp_test_data.xlsx"
    
    print("=== 第一步：生成PRPs ===")
    prps_flow = create_prps_generation_flow()
    prps_flow.run(shared)
    print(f"生成的PRPs: {shared['prps'][:200]}...")
    
    print("\n=== 第二步：生成并优化初始提示词 ===")
    initial_prompt_flow = create_initial_prompt_generation_flow()
    initial_prompt_flow.run(shared)
    print(f"最终初始提示词评分: {shared.get('current_score', 0)}分")
    
    print("\n=== 第三步：基于测试数据进行提示词优化 ===")
    shared["prompt"] = shared["final_initial_prompt"]  # 使用优化后的初始提示词
    optimization_flow = create_prompt_optimization_flow()
    optimization_flow.run(shared)
    
    print(f"\n最终提示词: {shared['final_prompt']}")
    print(f"总迭代次数: {shared['iteration_count']}")
    print(f"初始提示词优化次数: {shared['optimization_iteration']}")

if __name__ == "__main__":
    main()

