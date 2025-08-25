from pocketflow import Flow
from nodes import (PRPsGeneratorNode, PromptGeneratorNode, EvaluationNode, DecisionNode,
                   InitialPromptGeneratorNode, PromptScoringNode, PromptOptimizationDecisionNode,
                   InteractiveEvaluationNode, HumanFeedbackNode, PromptOptimizationNode)

def create_prps_generation_flow():
    """第一个flow：根据初始需求生成PRPs"""
    prps_node = PRPsGeneratorNode()
    return Flow(start=prps_node)

def create_initial_prompt_generation_flow():
    """第二个flow：根据PRPs生成初始prompt并迭代优化到8分以上"""
    initial_prompt_node = InitialPromptGeneratorNode()
    scoring_node = PromptScoringNode()
    optimization_decision_node = PromptOptimizationDecisionNode()
    
    # 连接节点
    initial_prompt_node >> scoring_node
    scoring_node >> optimization_decision_node
    
    # 设置分支：如果分数小于8分，回到初始提示词生成节点进行优化
    optimization_decision_node - "optimize" >> initial_prompt_node
    optimization_decision_node - "finish" >> None  # 结束流程
    
    return Flow(start=initial_prompt_node)

def create_interactive_evaluation_flow():
    """新的交互式评估flow：处理5行数据评估和人类反馈"""
    interactive_eval_node = InteractiveEvaluationNode()
    feedback_node = HumanFeedbackNode()

    # 连接节点
    interactive_eval_node >> feedback_node

    return Flow(start=interactive_eval_node)

def create_prompt_optimization_flow():
    """第三个flow：最终评估阶段 - 对所有测试数据进行完整评估和优化"""
    # 注意：这里不再从PromptGeneratorNode开始，因为提示词已经通过交互式评估优化过了
    # 直接从EvaluationNode开始，对所有数据进行评估
    eval_node = EvaluationNode()
    decision_node = DecisionNode()
    prompt_node = PromptGeneratorNode()  # 用于基于评估结果的进一步优化

    # 连接节点：先评估，再决策，如需优化则生成新提示词
    eval_node >> decision_node
    decision_node - "optimize" >> prompt_node
    prompt_node >> eval_node  # 优化后重新评估
    decision_node - "finish" >> None  # 结束流程

    return Flow(start=eval_node)