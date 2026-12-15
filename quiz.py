import requests
import random

def get_question():
    difficulty = random.randint(1, 3)
    url = f"https://engine.lifeis.porn/api/millionaire.php?qType={difficulty}&count=1"
    data = requests.get(url).json()
    first_question = data['data'][0]
    question = first_question['question']
    correct_answer = first_question['answers'][0]
    answers = first_question['answers']
    random.shuffle(answers)
    right_answer = answers.index(correct_answer) + 1
    print(question)

    for number, answer in enumerate(answers, start=1):
        print(number, answer)

    if int(input()) == right_answer:
        print("Верно")
    else:
        print("Неверно, правильный ответ", right_answer)
    return question, answers, right_answer

question, answers, right_answer = get_question()
print(question)
print(answers)
print(right_answer)