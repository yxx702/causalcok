# method= ["zero_shot", "zero_shot_cot", "few_shot", "few_shot_cot", "few_shot_cok"]
python run.py --dataset=coin_flip --dataset_path=./tasks/Coin/dataset/coin_flip.json --prompt_path=./tasks/Coin/prompt --method=zero_shot --model=glm-5 --limit_dataset_size=63 --max_length=256
