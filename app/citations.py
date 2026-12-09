import re


def cited_numbers(answer: str) -> set[int]:
    groups = re.findall(r"\[([\d, ]+)\]", answer)
    return {int(number) for group in groups for number in re.findall(r"\d+", group)}