# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python run.py --dataset=gsm8k --dataset_path=./tasks/gsm8k/dataset/test.jsonl --prompt_path=./tasks/gsm8k/prompt --method=few_shot_cot --model=glm-5 --limit_dataset_size=63 --max_length=256 \