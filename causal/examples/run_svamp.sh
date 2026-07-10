# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python run.py --dataset=svamp --dataset_path=./tasks/SVAMP/dataset/SVAMP.json --prompt_path=./tasks/SVAMP/prompt --method=few_shot_cok --model=deepseek-v3.2 --limit_dataset_size=63 --max_length=256