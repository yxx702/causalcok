# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python3 runminmax.py --dataset=arc-c --dataset_path=./tasks/ARC-c/dataset/ARC-Challenge-Test.jsonl --prompt_path=./tasks/ARC-c/prompt --method=causal --model=MiniMax-M2.1 --limit_dataset_size=87 --max_length=256 