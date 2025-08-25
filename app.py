import streamlit as st
import pandas as pd
import os
import json
from flow import create_prps_generation_flow, create_initial_prompt_generation_flow, create_prompt_optimization_flow, create_interactive_evaluation_flow

def init_shared_state():
    """初始化shared状态"""
    if 'shared' not in st.session_state:
        st.session_state.shared = {
            "requirement": None,
            "test_data": None,
            "prps": None,
            "variables": None,
            "initial_prompt": None,
            "initial_prompt_feedback": "无评估反馈", 
            "final_initial_prompt": None,
            "prompt": None,
            "evaluation_path": "prompt/评估模板.md",
            "evaluation_results": None,
            "iteration_count": 0,
            "optimization_iteration": 0,
            "max_iterations": 2,
            "target_score": 4.0,
            "final_prompt": None,
            "current_score": 0,
            # 交互式评估相关状态
            "current_batch_start": 0,
            "current_evaluated_batch": None,
            "human_feedback_summary": "",
            "ready_for_human_feedback": False,
            "interactive_evaluation_complete": False,
            "human_feedback_input": "",
            "current_batch_end": 0,
            "total_rows": 0,
            "is_batch_complete": False,
            "need_new_evaluation": True,
            "prompt_optimized": False
        }

def reset_shared_state():
    """重置所有生成的内容"""
    st.session_state.shared["prps"] = None
    st.session_state.shared["initial_prompt"] = None
    st.session_state.shared["initial_prompt_feedback"] = "无评估反馈"
    st.session_state.shared["final_initial_prompt"] = None
    st.session_state.shared["scoring_result"] = None
    st.session_state.shared["current_score"] = 0
    st.session_state.shared["optimization_iteration"] = 0
    st.session_state.shared["prompt"] = None
    st.session_state.shared["evaluation_feedback"] = None
    st.session_state.shared["evaluation_results"] = None
    st.session_state.shared["iteration_count"] = 0
    st.session_state.shared["final_prompt"] = None

def reset_from_step2():
    """从第二步开始重置（保留PRPs）"""
    st.session_state.shared["initial_prompt"] = None
    st.session_state.shared["initial_prompt_feedback"] = "无评估反馈"
    st.session_state.shared["final_initial_prompt"] = None
    st.session_state.shared["scoring_result"] = None
    st.session_state.shared["current_score"] = 0
    st.session_state.shared["optimization_iteration"] = 0
    st.session_state.shared["prompt"] = None
    st.session_state.shared["evaluation_results"] = None
    st.session_state.shared["iteration_count"] = 0
    st.session_state.shared["final_prompt"] = None

def reset_from_step3():
    """从第三步开始重置（保留PRPs和初始提示词）"""
    st.session_state.shared["prompt"] = None
    st.session_state.shared["evaluation_feedback"] = None
    st.session_state.shared["evaluation_results"] = None
    st.session_state.shared["iteration_count"] = 0
    st.session_state.shared["final_prompt"] = None
    # 重置交互式评估相关状态
    st.session_state.shared["current_batch_start"] = 0
    st.session_state.shared["current_evaluated_batch"] = None
    st.session_state.shared["human_feedback_summary"] = ""
    st.session_state.shared["ready_for_human_feedback"] = False
    st.session_state.shared["interactive_evaluation_complete"] = False
    st.session_state.shared["human_feedback_input"] = ""
    st.session_state.shared["current_batch_end"] = 0
    st.session_state.shared["total_rows"] = 0
    st.session_state.shared["is_batch_complete"] = False
    st.session_state.shared["need_new_evaluation"] = True
    st.session_state.shared["prompt_optimized"] = False

def main():
    st.title("提示词自动化生成系统")
    
    init_shared_state()
    
    # 侧边栏配置
    st.sidebar.header("系统配置")
    st.session_state.shared["max_iterations"] = st.sidebar.number_input(
        "最大迭代次数", min_value=1, max_value=10, value=2
    )
    st.session_state.shared["target_score"] = st.sidebar.number_input(
        "目标分数", min_value=1.0, max_value=5.0, value=4.0, step=1.0
    )
    
    # 模型选择配置
    st.sidebar.header("模型配置")
    model_options = {
        "qwen": "通义千问",
        "ds-v3": "豆包DeepSeek-V3", 
        "智谱glm": "智谱GLM",
        "gpt-4o": "GPT-4o"
    }
    
    selected_model_key = st.sidebar.selectbox(
        "选择模型",
        options=list(model_options.keys()),
        format_func=lambda x: model_options[x],
        index=0
    )
    st.session_state.shared["selected_model"] = selected_model_key
    
    # 显示当前选择的模型
    st.sidebar.info(f"当前模型: {model_options[selected_model_key]}")
    
    # 添加重置按钮
    st.sidebar.header("系统操作")
    if st.sidebar.button("🔄 重置所有内容", help="清空所有已生成的内容，重新开始"):
        # 清空所有生成的内容
        reset_shared_state()
        st.success("所有内容已重置！")
        st.rerun()
    
    # 输入数据配置
    st.header("📝 输入数据配置")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.subheader("需求输入")
        
        # 需求输入方式选择
        input_method = st.radio("需求输入方式", ["上传文件", "文本输入"])
        
        if input_method == "上传文件":
            requirement_file = st.file_uploader("上传需求文件", type=['txt'])
            if requirement_file:
                # 保存文件到临时位置
                temp_req_path = "workspace/temp_requirement.txt"
                with open(temp_req_path, 'w', encoding='utf-8') as f:
                    f.write(requirement_file.read().decode('utf-8'))
                st.session_state.shared["requirement"] = temp_req_path
                st.success("需求文件已上传")
        
        elif input_method == "文本输入":
            requirement_text = st.text_area("输入需求描述", height=200, placeholder="请详细描述您的产品需求...")
            
            if st.button("💾 保存需求", key="save_requirement"):
                if requirement_text.strip():
                    # 保存文本到临时文件
                    temp_req_path = "workspace/temp_requirement.txt"
                    os.makedirs("workspace", exist_ok=True)
                    with open(temp_req_path, 'w', encoding='utf-8') as f:
                        f.write(requirement_text)
                    st.session_state.shared["requirement"] = temp_req_path
                    st.success("需求已保存")
                else:
                    st.warning("请输入需求描述")
        
        # 显示当前需求状态
        if st.session_state.shared.get("requirement"):
            with st.expander("📋 查看当前需求"):
                try:
                    with open(st.session_state.shared["requirement"], 'r', encoding='utf-8') as f:
                        current_req = f.read()
                    st.text_area("当前需求内容", value=current_req, height=100, disabled=True)
                except:
                    st.error("无法读取需求文件")
    
    with col2:
        st.subheader("测试数据")
        test_data_file = st.file_uploader("上传测试数据", type=['xlsx', 'csv'])
        if test_data_file:
            if test_data_file.name.endswith('.xlsx'):
                df = pd.read_excel(test_data_file)
            else:
                df = pd.read_csv(test_data_file)
            
            # 保存文件到临时位置
            temp_data_path = "workspace/temp_test_data.xlsx"
            df.to_excel(temp_data_path, index=False)
            st.session_state.shared["test_data"] = temp_data_path
            
            st.success("测试数据已上传")
            
            # 显示数据字段信息
            st.info(f"测试数据包含以下字段：{', '.join(df.columns.tolist())}")
            
            # Variables配置
            st.subheader("📋 变量配置")
            st.write("系统将自动使用测试数据的所有字段作为提示词变量：")
            
            # 直接使用测试数据的字段作为variables
            variables = df.columns.tolist()
            st.session_state.shared["variables"] = variables
            
            # 显示当前的variables
            st.write("**当前变量列表：**")
            for var in variables:
                st.success(f"✅ {var}")

    with col3:
        st.subheader("评估模板")
        evaluation_file = st.file_uploader("上传评估模板文件(可选)", type=['txt', 'md'], key="evaluation_file")
        if evaluation_file:
            eval_ext = evaluation_file.name.split('.')[-1]
            eval_save_path = f"workspace/temp_evaluation.{eval_ext}"
            with open(eval_save_path, "wb") as f:
                f.write(evaluation_file.getbuffer())
            st.session_state.shared["evaluation_path"] = eval_save_path
            st.success(f"评估模板已上传: {evaluation_file.name}")

        # 显示当前评估模板状态和内容
        current_eval_path = st.session_state.shared.get("evaluation_path", "prompt/评估模板.md")
        if current_eval_path:
            st.info(f"当前评估模板: {current_eval_path}")

            # 添加查看当前评估模板内容的功能
            with st.expander("📋 查看当前评估模板内容"):
                try:
                    with open(current_eval_path, 'r', encoding='utf-8') as f:
                        eval_content = f.read()
                    st.text_area("评估模板内容", value=eval_content, height=200, disabled=True)
                except FileNotFoundError:
                    st.error(f"评估模板文件未找到: {current_eval_path}")
                except Exception as e:
                    st.error(f"读取评估模板时出错: {str(e)}")
    
    # 流程执行
    st.header("🔄 流程执行")
    
    # Flow 1: 生成PRPs
    st.subheader("第一步：生成PRPs")
    if st.button("🚀 生成PRPs", key="flow1"):
        # 清空之前生成的所有内容，重新开始整个流程
        reset_shared_state()
        
        if st.session_state.shared["requirement"]:
            with st.spinner("正在生成PRPs..."):
                try:
                    prps_flow = create_prps_generation_flow()
                    prps_flow.run(st.session_state.shared)
                    st.success("PRPs生成完成！")
                except Exception as e:
                    st.error(f"生成PRPs时出错: {str(e)}")
        else:
            st.warning("请先上传需求文件")
    
    if st.session_state.shared.get("prps"):
        st.text_area("生成的PRPs", value=st.session_state.shared["prps"], height=150, disabled=True)
        
        # 增加PRPs编辑功能
        with st.expander("✏️ 编辑PRPs"):
            edited_prps = st.text_area(
                "修改PRPs内容", 
                value=st.session_state.shared["prps"], 
                height=200,
                key="edit_prps"
            )
            
            if st.button("💾 保存修改", key="save_prps"):
                if edited_prps.strip():
                    # 保存修改后的PRPs到文件
                    prps_file_path = "workspace/prps.txt"
                    os.makedirs("workspace", exist_ok=True)
                    with open(prps_file_path, 'w', encoding='utf-8') as f:
                        f.write(edited_prps)
                    
                    # 更新session_state
                    st.session_state.shared["prps"] = edited_prps
                    st.success("PRPs已更新！")
                    st.rerun()  # 刷新页面显示最新内容
                else:
                    st.warning("PRPs内容不能为空")
    
    # Flow 2: 生成并优化初始提示词
    st.subheader("第二步：生成并优化初始提示词")
    if st.button("🎯 生成初始提示词", key="flow2"):
        # 清空之前生成的相关内容，重新开始
        reset_from_step2()
        
        prps_file_path = r"workspace/prps.txt"
        if os.path.exists(prps_file_path):
            with open(prps_file_path, 'r', encoding='utf-8') as f:
                st.session_state.shared["prps"] = f.read()
        print(f"已加载现有PRPs文件: {prps_file_path}")
        if st.session_state.shared.get("prps"):
            with st.spinner("正在生成并优化初始提示词..."):
                try:
                    initial_prompt_flow = create_initial_prompt_generation_flow()
                    initial_prompt_flow.run(st.session_state.shared)
                    st.success(f"初始提示词生成完成！评分: {st.session_state.shared.get('current_score', 0)}分")
                except Exception as e:
                    st.error(f"生成初始提示词时出错: {str(e)}")
        else:
            st.warning("请先生成PRPs")
    
    if st.session_state.shared.get("final_initial_prompt"):
        st.text_area("最终初始提示词", value=st.session_state.shared["final_initial_prompt"], height=200, disabled=True)
        st.info(f"当前评分: {st.session_state.shared.get('current_score', 0)}分")
        
        # 增加初始提示词编辑功能
        with st.expander("✏️ 编辑初始提示词"):
            edited_initial_prompt = st.text_area(
                "修改初始提示词内容", 
                value=st.session_state.shared["final_initial_prompt"], 
                height=250,
                key="edit_initial_prompt"
            )
            
            if st.button("💾 保存修改", key="save_initial_prompt"):
                if edited_initial_prompt.strip():
                    # 保存修改后的初始提示词到文件
                    initial_prompt_file_path = "workspace/final_initial_prompt.txt"
                    os.makedirs("workspace", exist_ok=True)
                    with open(initial_prompt_file_path, 'w', encoding='utf-8') as f:
                        f.write(edited_initial_prompt)
                    
                    # 更新session_state
                    st.session_state.shared["final_initial_prompt"] = edited_initial_prompt
                    st.success("初始提示词已更新！")
                    st.rerun()  # 刷新页面显示最新内容
                else:
                    st.warning("初始提示词内容不能为空")
    
    # Flow 3: 基于测试数据优化
    st.subheader("第三步：基于测试数据进行提示词优化")

    # 3.1 交互式评估阶段
    if not st.session_state.shared.get("interactive_evaluation_complete", False):
        st.write("**阶段1：交互式评估（每次评估5行数据）**")

        if st.button("🔍 开始交互式评估", key="start_interactive"):
            # 清空之前优化生成的内容，重新开始
            reset_from_step3()

            if st.session_state.shared.get("final_initial_prompt") and st.session_state.shared.get("test_data") is not None:
                st.session_state.shared["prompt"] = st.session_state.shared["final_initial_prompt"]
                st.success("交互式评估已开始！")
                st.rerun()
            else:
                st.warning("请先完成前两步并上传测试数据")

        # 显示当前批次评估
        if st.session_state.shared.get("prompt") and not st.session_state.shared.get("interactive_evaluation_complete", False):
            # 显示当前提示词
            st.write("**当前提示词：**")
            current_prompt = st.session_state.shared.get("prompt", "")
            st.text_area("当前使用的提示词", value=current_prompt, height=150, disabled=True, key="current_prompt_display")

            # 提示词编辑功能
            with st.expander("✏️ 编辑当前提示词"):
                edited_prompt = st.text_area(
                    "修改提示词内容",
                    value=current_prompt,
                    height=200,
                    key="edit_current_prompt"
                )

                if st.button("💾 保存提示词修改", key="save_current_prompt"):
                    if edited_prompt.strip():
                        st.session_state.shared["prompt"] = edited_prompt
                        st.session_state.shared["current_evaluated_batch"] = None  # 清空评估结果
                        st.session_state.shared["prompt_optimized"] = True  # 标记为手动修改
                        st.success("提示词已更新！")
                        st.rerun()
                    else:
                        st.warning("提示词内容不能为空")

            # 重新评估当前批次按钮（当提示词被优化或手动修改后显示）
            if (st.session_state.shared.get("prompt_optimized", False) or
                st.session_state.shared.get("current_evaluated_batch") is None):
                if st.button("🔄 重新评估当前批次", key="re_evaluate_batch", type="secondary"):
                    with st.spinner("正在重新评估当前批次数据..."):
                        try:
                            interactive_flow = create_interactive_evaluation_flow()
                            interactive_flow.run(st.session_state.shared)
                            st.session_state.shared["prompt_optimized"] = False  # 重置优化标记
                            st.success("当前批次重新评估完成！")
                            st.rerun()
                        except Exception as e:
                            st.error(f"重新评估当前批次时出错: {str(e)}")

            # 显示进度信息
            current_start = st.session_state.shared.get("current_batch_start", 0)
            total_rows = st.session_state.shared.get("total_rows", 0)
            if total_rows > 0:
                progress = min(current_start / total_rows, 1.0)
                st.progress(progress)
                st.write(f"进度: {current_start}/{total_rows} 行")

            # 自动评估当前批次（仅在需要新评估且不是刚优化完提示词的情况下）
            if (st.session_state.shared.get("current_evaluated_batch") is None and
                st.session_state.shared.get("need_new_evaluation", False) and
                not st.session_state.shared.get("prompt_optimized", False)):
                with st.spinner("正在评估当前批次数据..."):
                    try:
                        interactive_flow = create_interactive_evaluation_flow()
                        interactive_flow.run(st.session_state.shared)
                        st.session_state.shared["need_new_evaluation"] = False
                        st.rerun()
                    except Exception as e:
                        st.error(f"评估当前批次时出错: {str(e)}")

            # 显示评估结果表格
            if st.session_state.shared.get("current_evaluated_batch") is not None:
                st.write("**当前批次评估结果：**")

                # 显示输入数据和模型回答
                display_df = st.session_state.shared["current_evaluated_batch"].copy()

                # 只显示输入列和回答列，不显示评估结果列（太复杂）
                input_cols = [col for col in display_df.columns if col not in ["回答", "评估结果"]]
                display_cols = input_cols + ["回答"]

                st.dataframe(display_df[display_cols], use_container_width=True)

                # 计算并显示各维度分数
                st.write("**各维度评分：**")
                scores_summary = {}

                for _, row in display_df.iterrows():
                    if pd.notna(row["评估结果"]):
                        try:
                            eval_data = json.loads(row["评估结果"])
                            for dimension in eval_data["evaluation_dimensions"].values():
                                for sub_dim in dimension["sub_dimensions"].values():
                                    sub_dim_name = sub_dim['name']
                                    score = sub_dim['score']

                                    if sub_dim_name not in scores_summary:
                                        scores_summary[sub_dim_name] = []
                                    scores_summary[sub_dim_name].append(score)
                        except:
                            continue

                # 显示平均分数
                if scores_summary:
                    score_cols = st.columns(min(len(scores_summary), 4))
                    for i, (dim_name, scores) in enumerate(scores_summary.items()):
                        avg_score = sum(scores) / len(scores) if scores else 0
                        with score_cols[i % 4]:
                            st.metric(dim_name, f"{avg_score:.2f}分")

                # 人类反馈输入
                st.write("**请提供您的反馈：**")
                feedback_input = st.text_area(
                    "对当前5个输出的反馈（如果没有问题可以留空）：",
                    value=st.session_state.shared.get("human_feedback_input", ""),
                    height=100,
                    placeholder="请描述您对这5个回答的看法，包括哪些地方需要改进..."
                )

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✅ 无问题，继续下一批", key="no_feedback"):
                        # 更新批次开始位置
                        st.session_state.shared["current_batch_start"] = st.session_state.shared.get("current_batch_end", 0)
                        st.session_state.shared["human_feedback_input"] = ""
                        st.session_state.shared["current_evaluated_batch"] = None  # 清空当前评估结果
                        st.session_state.shared["need_new_evaluation"] = True  # 标记需要新的评估

                        # 检查是否完成所有数据
                        if st.session_state.shared.get("is_batch_complete", False):
                            st.session_state.shared["interactive_evaluation_complete"] = True
                            st.success("交互式评估完成！现在可以进行最终评估。")

                        st.rerun()

                with col2:
                    if st.button("📝 提交反馈并优化", key="submit_feedback"):
                        if feedback_input.strip():
                            # 添加反馈到总结中
                            current_summary = st.session_state.shared.get("human_feedback_summary", "")
                            batch_info = f"第{st.session_state.shared.get('current_batch_start', 0)+1}-{st.session_state.shared.get('current_batch_end', 0)}行数据反馈"
                            new_feedback = f"{batch_info}: {feedback_input.strip()}"

                            if current_summary:
                                st.session_state.shared["human_feedback_summary"] = current_summary + "\n\n" + new_feedback
                            else:
                                st.session_state.shared["human_feedback_summary"] = new_feedback

                            # 使用反馈优化提示词
                            with st.spinner("正在根据反馈优化提示词..."):
                                try:
                                    from nodes import PromptOptimizationNode
                                    opt_node = PromptOptimizationNode()
                                    optimized_prompt = opt_node.exec(opt_node.prep(st.session_state.shared))
                                    st.session_state.shared["prompt"] = optimized_prompt
                                    st.success("提示词已根据反馈进行优化！")
                                except Exception as e:
                                    st.error(f"优化提示词时出错: {str(e)}")

                            # 注意：不更新批次开始位置，保持在当前批次
                            st.session_state.shared["human_feedback_input"] = ""
                            st.session_state.shared["current_evaluated_batch"] = None  # 清空当前评估结果
                            st.session_state.shared["need_new_evaluation"] = False  # 不自动评估，等待用户手动触发
                            st.session_state.shared["prompt_optimized"] = True  # 标记提示词已优化

                            st.rerun()
                        else:
                            st.warning("请输入反馈内容")

            # 添加结束交互阶段的按钮
            st.write("---")
            if st.button("🏁 结束交互阶段，进入最终评估迭代", key="end_interactive", type="primary"):
                st.session_state.shared["interactive_evaluation_complete"] = True
                st.success("交互式评估阶段已结束！现在可以进行最终评估及迭代优化。")
                st.rerun()

    # 3.2 最终评估阶段
    else:
        st.write("**阶段2：最终评估（评估所有数据）**")

        # 保留并显示阶段1的信息
        st.write("---")
        st.write("**阶段1完成情况：**")

        # 显示交互式评估的进度信息
        total_rows = st.session_state.shared.get("total_rows", 0)
        if total_rows > 0:
            st.info(f"✅ 交互式评估已完成，共评估了 {total_rows} 行测试数据")

        # 显示当前使用的提示词
        if st.session_state.shared.get("prompt"):
            st.write("**当前提示词（来自阶段1）：**")
            st.text_area("阶段1最终提示词", value=st.session_state.shared["prompt"], height=150, disabled=True, key="stage1_final_prompt")

        st.write("---")

        if st.button("🚀 开始最终评估", key="final_eval"):
                if st.session_state.shared.get("prompt") and st.session_state.shared.get("test_data") is not None:
                    with st.spinner("正在进行最终评估及迭代优化..."):
                        try:
                            # 重置迭代计数，开始最终评估流程
                            st.session_state.shared["iteration_count"] = 0
                            st.session_state.shared["evaluation_feedback"] = st.session_state.shared.get("human_feedback_summary", "")

                            optimization_flow = create_prompt_optimization_flow()
                            optimization_flow.run(st.session_state.shared)
                            st.success("最终评估及迭代优化完成！")
                        except Exception as e:
                            st.error(f"出错: {str(e)}")
                else:
                    st.warning("请先完成交互式评估阶段")
    
    # 最终结果展示
    if st.session_state.shared.get("final_prompt"):
        st.header("🎉 最终结果")
        st.text_area("最终提示词", value=st.session_state.shared["final_prompt"], height=300, disabled=True)
        
        # 展示第三步的总体平均分和各子维度分数
        decision = st.session_state.shared.get("decision")
        if decision:
            avg_score = decision.get("avg_score")
            dim_scores = decision.get("dim_scores")
            if avg_score is not None:
                st.markdown(f"### 🏆 第三步最终总体平均分：**{avg_score:.2f}**")
            if dim_scores and isinstance(dim_scores, dict):
                st.markdown("#### 各子维度分数：")
                for dim, score in dim_scores.items():
                    st.write(f"- {dim}：{score}分")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("总迭代次数", st.session_state.shared.get("iteration_count", 0)-1)
        with col2:
            st.metric("初始提示词优化次数", st.session_state.shared.get("optimization_iteration", 0))
    
    # 状态监控
    with st.expander("📊 系统状态"):
        st.json({
            "PRPs已生成": bool(st.session_state.shared.get("prps")),
            "初始提示词已生成": bool(st.session_state.shared.get("final_initial_prompt")),
            "最终提示词已生成": bool(st.session_state.shared.get("final_prompt")),
            "当前迭代次数": st.session_state.shared.get("iteration_count", 0),
            "当前评分": st.session_state.shared.get("current_score", 0)
        })
        
        # 添加重置提示
        st.info("💡 提示：点击各步骤按钮可以重新生成该步骤及后续步骤的内容")

if __name__ == "__main__":
    main()






