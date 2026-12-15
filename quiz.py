import requests
import random

def get_question(difficulty=0):
    if difficulty == 0:
        difficulty = random.randint(1, 3)
    url = f"https://engine.lifeis.porn/api/millionaire.php?qType={difficulty}&count=1"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()
    first_question = data['data'][0]
    question = first_question['question']
    correct_answer = first_question['answers'][0]
    answers = first_question['answers']
    random.shuffle(answers)
    right_answer = answers.index(correct_answer) + 1

    for number, answer in enumerate(answers, start=1):
        print(number, answer)

    return question, answers, right_answer