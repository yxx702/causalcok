# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python run.py --dataset=aqua --dataset_path=./tasks/AQuA/dataset/test.json --prompt_path=./tasks/AQuA/prompt --method=zero_shot --model=glm-5 --limit_dataset_size=63 --max_length=256