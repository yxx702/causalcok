# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python run.py --dataset=openbookqa --dataset_path=./tasks/OpenbookQA/dataset/test.jsonl --prompt_path=./tasks/OpenbookQA/prompt --method=few_shot_cot --model=deepseek-v3.2  --limit_dataset_size=63   --max_length=256