# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python run.py --dataset=sports --dataset_path=./tasks/Sports/dataset/task.json --prompt_path=./tasks/Sports/prompt --method=zero_shot --model=glm-5 --limit_dataset_size=63 --max_length=256