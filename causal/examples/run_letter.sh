# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python run.py --dataset=last_letters --dataset_path=./tasks/Letter/dataset/last_letters.json --prompt_path=./tasks/Letter/prompt --method=zero_shot --model=glm-5 --limit_dataset_size=63 --max_length=256