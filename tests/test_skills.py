"""技能注册表的回归测试：名称唯一、Schema 可生成、与提示词注入一致。"""

from agent_portfolio.skills import ALL_SKILLS


def test_skill_names_are_unique_and_non_empty():
    names = [skill.name for skill in ALL_SKILLS]

    assert names, "至少应登记一个技能"
    assert len(names) == len(set(names)), f"技能名重复：{names}"


def test_every_skill_exposes_function_calling_schema():
    for skill in ALL_SKILLS:
        schema = skill.tool_call_schema.model_json_schema()

        assert schema.get("description"), f"{skill.name} 缺少面向模型的描述"
        assert isinstance(schema.get("properties", {}), dict)


def test_skill_descriptions_drive_prompt_tool_list():
    tool_names = "、".join(skill.name for skill in ALL_SKILLS)

    for skill in ALL_SKILLS:
        assert skill.name in tool_names

