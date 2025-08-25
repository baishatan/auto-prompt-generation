from utils.call_llm import call_llm
import re

def extract_between_tags(tag: str, string: str, strip: bool = False) -> list[str]:
            ext_list = re.findall(f"<{tag}>(.+?)</{tag}>", string, re.DOTALL)
            if strip:
                ext_list = [e.strip() for e in ext_list]
            return ext_list

def remove_empty_tags(text):
    return re.sub(r'\n<(\w+)>\s*</\1>\n', '', text, flags=re.DOTALL)

def strip_last_sentence(text):
    sentences = text.split('. ')
    if sentences[-1].startswith("Let me know"):
        sentences = sentences[:-1]
        result = '. '.join(sentences)
        if result and not result.endswith('.'):
            result += '.'
        return result
    else:
        return text

def extract_prompt(metaprompt_response):
    between_tags = extract_between_tags("Instructions", metaprompt_response)[0]
    return between_tags[:500] + strip_last_sentence(remove_empty_tags(remove_empty_tags(between_tags[500:]).strip()).strip())

def prompt_generator(task, variables: list[str], model):           
    variable_string = ""
    if variables:
        for variable in variables:
            variable_string += "\n{$" + variable.upper() + "}"
    
    assistant_partial = "<Inputs>"
    if variable_string:
        assistant_partial += variable_string + "\n</Inputs>\n<Instructions Structure>"
    
    messages = [{"role": "user", "content": task},
                {"role": "assistant", "content": assistant_partial}]
    response = call_llm(messages, model)
    return response