# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]

python run.py --dataset=csqa --dataset_path=./tasks/CSQA/dataset/dev_rand_split.jsonl --prompt_path=./tasks/CSQA/prompt --method=zero_shot --model=glm-5 --limit_dataset_size=63 --max_length=256 \