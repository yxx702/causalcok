# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python run.py  --dataset=boolq --dataset_path=./tasks/BoolQ/dataset/dev.jsonl --prompt_path=./tasks/BoolQ/prompt --method=zero_shot --model=glm-5 --limit_dataset_size=63 --max_length=256 \