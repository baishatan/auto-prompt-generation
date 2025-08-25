from pocketflow import Node
import os
from utils.call_llm import call_llm
from tools.evaluation_tool import EvaluationTool
import pandas as pd
import json
import datetime
import re
from utils.apiLLM import qwen_llm
from prompt.main_prompt import *
from tools.str_2_json import to_json
from tools.tag_extract import extract_prompt, prompt_generator
import streamlit as st

class PRPsGeneratorNode(Node):
    def prep(self, shared):
        return shared["requirement"], shared.get("selected_model", "gpt4o")
    
    def exec(self, inputs):
        requirement, model = inputs
        # 读取需求文件内容
        with open(requirement, 'r', encoding='utf-8') as f:
            requirement = f.read()

        prompt = PROMPT_PRP_GENERATOR.replace("{$REQUIREMENT}", requirement)

        result = call_llm(prompt, model)
        # 保存prps
        with open("workspace/prps.txt", 'w', encoding='utf-8') as f:
            f.write(result)
        return result
    
    def post(self, shared, prep_res, exec_res):
        shared["prps"] = exec_res

class InitialPromptGeneratorNode(Node):
    def prep(self, shared):
        return shared["prps"], shared.get("initial_prompt_feedback", "无评估反馈"), shared["variables"], shared.get("initial_prompt", ""), shared.get("selected_model", "gpt4o")
    
    def exec(self, inputs):
        prps, feedback, variables, initial_prompt, model = inputs
        
        if feedback != "无评估反馈":
            initial_prompt_with_feedback = INITIAL_PROMPT_WITH_FEEDBACK.replace("{prps}", prps).replace("{feedback}", feedback).replace("{initial_prompt}", initial_prompt)
            result = prompt_generator(initial_prompt_with_feedback, variables, model)
            result = extract_prompt(result)
        else:
            task = INITIAL_PROMPT_TASK.replace("{prps}", prps) 
            prompt = PROMPT_GENERATOR.replace("{{TASK}}", task)
            result = prompt_generator(prompt, variables, model)
            result = extract_prompt(result)
        return result
    
    def post(self, shared, prep_res, exec_res):
        shared["initial_prompt"] = exec_res

class PromptScoringNode(Node):
    def prep(self, shared):
        return shared["initial_prompt"], shared["prps"], shared["variables"], shared.get("selected_model", "gpt4o")
    
    def exec(self, inputs):
        initial_prompt, prps, variables, model = inputs
        
        variable_string = ""
        if variables:
            for variable in variables:
                variable_string += "\n{$" + variable.upper() + "}"
        
        prompt_scoring = PROMPT_SCORING.replace("{prps}", prps).replace("{initial_prompt}", initial_prompt).replace("{variable_string}", variable_string)   
        
        return call_llm(prompt_scoring, model)
    
    def post(self, shared, prep_res, exec_res):
        shared["scoring_result"] = exec_res
        
        # 解析JSON格式的分数
        try:           
            scoring_data = to_json(exec_res)
            
            # 计算各维度分数总和
            total_score = 0
            dimension_scores = {}
            
            for dimension, data in scoring_data.items():
                if dimension != "改进建议" and isinstance(data, dict) and "score" in data:
                    score = data["score"]
                    dimension_scores[dimension] = score
                    total_score += score
            
            shared["current_score"] = total_score
            
            # 打印各维度分数
            print("各维度评分详情：")
            for dimension, score in dimension_scores.items():
                print(f"  {dimension}: {score}分")
            print(f"总分: {total_score}分")
            
        except Exception as e:
            print(f"解析评分结果失败: {e}")
            shared["current_score"] = 0

class PromptOptimizationDecisionNode(Node):
    def prep(self, shared):
        return shared.get("current_score", 0), shared["scoring_result"]
    
    def exec(self, inputs):
        current_score, scoring_result = inputs
        return {"score": current_score, "feedback": scoring_result}
    
    def post(self, shared, prep_res, exec_res):
        score = exec_res["score"]
        
        if score >= 8.0:
            shared["final_initial_prompt"] = shared["initial_prompt"]
            return "finish"
        else:
            shared["initial_prompt_feedback"] = exec_res["feedback"]
            shared["optimization_iteration"] = shared.get("optimization_iteration", 0) + 1
            
            # 防止无限循环
            if shared["optimization_iteration"] >= shared["max_iterations"]:
                shared["final_initial_prompt"] = shared["initial_prompt"]
                return "finish"
            
            return "optimize"

class PromptGeneratorNode(Node):
    def prep(self, shared):
        return shared["prps"], shared["evaluation_feedback"], shared.get("prompt", shared.get("final_initial_prompt", "")), shared["variables"], shared.get("selected_model", "gpt4o")
    
    def exec(self, inputs):
        prps, feedback, initial_prompt, variables, model = inputs

        if feedback:
            prompt = PROMPT_GENERATOR_WITH_FEEDBACK.replace("{prps}", prps).replace("{feedback}", feedback).replace("{initial_prompt}", initial_prompt)
            result_prompt = prompt_generator(prompt, variables, model)
            result_prompt = extract_prompt(result_prompt)
            return result_prompt
        else:
            return initial_prompt
           
    def post(self, shared, prep_res, exec_res):
        shared["prompt"] = exec_res

class InteractiveEvaluationNode(Node):
    """交互式评估节点：处理前5行数据的评估和人类反馈"""

    def prep(self, shared):
        return (shared["prompt"], shared["test_data"], shared.get("variables", []),
                shared["evaluation_path"], shared.get("selected_model", "gpt4o"),
                shared.get("current_batch_start", 0), shared.get("human_feedback_summary", ""))

    def exec(self, inputs):
        prompt, test_data_path, variables, evaluation_path, model, batch_start, feedback_summary = inputs

        # 读取测试数据
        if isinstance(test_data_path, str):
            df = pd.read_excel(test_data_path)
        elif isinstance(test_data_path, pd.DataFrame):
            df = test_data_path
        else:
            raise ValueError("测试数据格式不正确")

        # 获取当前批次的5行数据
        batch_end = min(batch_start + 5, len(df))
        current_batch = df.iloc[batch_start:batch_end].copy()

        # 使用生成的提示词处理当前批次数据
        results = []
        filled_prompts = []
        for _, row in current_batch.iterrows():
            # 构建完整提示词
            filled_prompt = prompt
            # 根据variables替换对应变量
            for variable in variables:
                if variable in current_batch.columns:
                    placeholder = f"{{${variable.upper()}}}"
                    if placeholder in filled_prompt:
                        filled_prompt = filled_prompt.replace(placeholder, str(row[variable]))
                else:
                    print(f"Warning: variable '{variable}' not in test data columns!")
            filled_prompts.append(filled_prompt)
            # 调用大模型获取回答
            result = call_llm(filled_prompt, model)
            results.append(result)

        # 添加回答列
        current_batch["回答"] = results

        # 使用评估工具评估结果
        evaluation_tool = EvaluationTool(evaluation_path, output_excel_path=f'workspace/交互阶段评估结果_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx')

        input_columns = {col: col for col in current_batch.columns if col != "回答"}
        evaluated_batch = evaluation_tool.evaluate_batch(
            current_batch,
            input_columns=input_columns,
            result_column="回答"
        )

        return {
            "evaluated_batch": evaluated_batch,
            "batch_start": batch_start,
            "batch_end": batch_end,
            "total_rows": len(df),
            "is_complete": batch_end >= len(df)
        }

    def post(self, shared, prep_res, exec_res):
        shared["current_evaluated_batch"] = exec_res["evaluated_batch"]
        shared["current_batch_start"] = exec_res["batch_start"]
        shared["current_batch_end"] = exec_res["batch_end"]
        shared["total_rows"] = exec_res["total_rows"]
        shared["is_batch_complete"] = exec_res["is_complete"]

class HumanFeedbackNode(Node):
    """人类反馈节点：收集和处理人类对当前批次的反馈"""

    def prep(self, shared):
        return (shared["current_evaluated_batch"], shared.get("human_feedback_summary", ""),
                shared.get("selected_model", "gpt4o"))

    def exec(self, inputs):
        evaluated_batch, existing_feedback_summary, model = inputs

        # 这个节点主要用于在Streamlit界面中展示结果和收集反馈
        # 实际的反馈收集在app.py中处理
        return {
            "batch_data": evaluated_batch,
            "ready_for_feedback": True
        }

    def post(self, shared, prep_res, exec_res):
        shared["ready_for_human_feedback"] = True

class PromptOptimizationNode(Node):
    """基于人类反馈优化提示词的节点"""

    def prep(self, shared):
        return (shared["prps"], shared.get("human_feedback_summary", ""),
                shared["prompt"], shared["variables"], shared.get("selected_model", "gpt4o"))

    def exec(self, inputs):
        prps, feedback_summary, current_prompt, variables, model = inputs

        if feedback_summary and feedback_summary.strip():
            # 使用反馈优化提示词
            optimization_prompt = OPTIMIZATION_PROMPT.replace("{prps}", prps).replace("{current_prompt}", current_prompt).replace("{feedback_summary}", feedback_summary)
            optimized_prompt = prompt_generator(optimization_prompt, variables, model)
            optimized_prompt = extract_prompt(optimized_prompt)
            return optimized_prompt
        else:
            # 没有反馈，返回原提示词
            return current_prompt

    def post(self, shared, prep_res, exec_res):
        shared["prompt"] = exec_res

class EvaluationNode(Node):
    def prep(self, shared):
        return shared["prompt"], shared["test_data"], shared.get("variables", []), shared["evaluation_path"], shared.get("selected_model", "gpt4o")
    
    def exec(self, inputs):
        prompt, test_data_path, variables, evaluation_path, model = inputs
        
        # 如果是文件路径，读取数据
        if isinstance(test_data_path, str):
            df = pd.read_excel(test_data_path)
        # 如果是DataFrame，直接使用
        elif isinstance(test_data_path, pd.DataFrame):
            df = test_data_path
        else:
            raise ValueError("测试数据格式不正确")
        
        # 使用生成的提示词处理测试数据
        results = []
        filled_prompts = []
        for _, row in df.iterrows():
            # 构建完整提示词
            filled_prompt = prompt
            # 根据variables替换对应变量
            for variable in variables:
                if variable in df.columns:
                    placeholder = f"{{${variable.upper()}}}"
                    if placeholder in filled_prompt:
                        filled_prompt = filled_prompt.replace(placeholder, str(row[variable]))
                else:
                    print(f"Warning: variable '{variable}' not in test data columns!")
            
            filled_prompts.append(filled_prompt)
            # 直接调用大模型获取回答
            result = call_llm(filled_prompt, model)
            results.append(result)
        
        # 添加回答列
        df["提示词"] = filled_prompts
        df["回答"] = results
        
        # 保存结果到带时间戳的Excel文件
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join("workspace")
        os.makedirs(output_dir, exist_ok=True)
        
        output_filename = os.path.basename(test_data_path) + f"_{timestamp}.xlsx"
        output_path = os.path.join(output_dir, output_filename)
        df.to_excel(output_path, index=False)
        
        # 使用评估工具评估结果
        output_excel_path = os.path.join(output_dir, f"评估结果_{timestamp}.xlsx")
        evaluation_tool = EvaluationTool(evaluation_path, output_excel_path)
        
        input_columns = {col: col for col in df.columns if col != "回答"}
        evaluated_df = evaluation_tool.evaluate_batch(
            df, 
            input_columns=input_columns,
            result_column="回答"
        )
        
        return evaluated_df
    
    def post(self, shared, prep_res, exec_res):
        shared["evaluation_results"] = exec_res

class DecisionNode(Node):
    def prep(self, shared):
        return shared["evaluation_results"], shared["target_score"], shared["iteration_count"], shared["max_iterations"], shared.get("selected_model", "gpt4o")
    
    def exec(self, inputs):
        eval_results, target_score, iteration_count, max_iterations, model = inputs
        
        # 计算每个子维度的平均分数
        sub_dim_scores = {}
        feedback_list = []
        
        for _, row in eval_results.iterrows():
            if pd.notna(row["评估结果"]):
                try:
                    eval_data = json.loads(row["评估结果"])
                    for dimension in eval_data["evaluation_dimensions"].values():
                        for sub_dim in dimension["sub_dimensions"].values():
                            sub_dim_name = sub_dim['name']
                            score = sub_dim['score']
                            
                            if sub_dim_name not in sub_dim_scores:
                                sub_dim_scores[sub_dim_name] = []
                            sub_dim_scores[sub_dim_name].append(score)
                            
                            if score < target_score:
                                feedback_list.append(f"{sub_dim_name}: {sub_dim['feedback']}")
                except:
                    continue
        
        # 计算每个子维度的平均分
        avg_scores_by_dim = {}
        for dim_name, scores in sub_dim_scores.items():
            avg_scores_by_dim[dim_name] = sum(scores) / len(scores) if scores else 0
        
        # 计算总体平均分
        all_scores = [score for scores in sub_dim_scores.values() for score in scores]
        avg_score = sum(all_scores) / len(all_scores) if all_scores else 0
        
        # 判断是否需要继续优化 - 检查是否有子维度平均分低于3分
        low_score_dims = [dim for dim, score in avg_scores_by_dim.items() if score < target_score]
        need_optimize = len(low_score_dims) > 0 and iteration_count < max_iterations
        
        # 格式化所有子维度分数输出
        dim_scores_str = ", ".join([f"{dim}: {score:.2f}分" for dim, score in avg_scores_by_dim.items()])

        # 总结feedback
        feedback_result = "无评估反馈"
        if feedback_list:
            feedback_sum = "，".join(feedback_list)
            prompt = FEEDBACK_SUMMARIZE.replace("{feedback_sum}", feedback_sum)
            feedback_result = call_llm(prompt, model)
            print("反馈总结:", feedback_result)
        else:
            feedback_sum = ""

        if need_optimize:
            print(f"---------------------继续优化，总体平均分：{avg_score:.2f}，子维度分数：{dim_scores_str}，迭代次数：{iteration_count}-----------------------")
            return {"action": "optimize", "avg_score": avg_score, "feedback": feedback_result, "dim_scores": avg_scores_by_dim}
        else:
            print(f"---------------------优化完成，总体平均分：{avg_score:.2f}，子维度分数：{dim_scores_str}，迭代次数：{iteration_count}-----------------------")
            return {"action": "finish", "avg_score": avg_score, "feedback": feedback_result, "dim_scores": avg_scores_by_dim}
    
    def post(self, shared, prep_res, exec_res):
        shared["decision"] = exec_res

        # 结合人类反馈和系统评估反馈
        system_feedback = exec_res["feedback"]
        human_feedback = shared.get("human_feedback_summary", "")

        if human_feedback and system_feedback != "无评估反馈":
            combined_feedback = f"人类反馈总结：\n{human_feedback}\n\n系统评估反馈：\n{system_feedback}"
        elif human_feedback:
            combined_feedback = f"人类反馈总结：\n{human_feedback}"
        else:
            combined_feedback = system_feedback

        shared["evaluation_feedback"] = combined_feedback
        shared["iteration_count"] += 1

        if exec_res["action"] == "finish":
            shared["final_prompt"] = shared["prompt"]
            # 保存最终prompt
            with open("workspace/temp_final_prompt.txt", 'w', encoding='utf-8') as f:
                f.write(shared["final_prompt"])
        return exec_res["action"]