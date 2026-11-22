import torch
from pathlib import Path

checkpoint = Path(
    "IndicLID/models/indiclid-bert/basline_nn_simple.pt"
)

print("PyTorch:", torch.__version__)
print("Checkpoint exists:", checkpoint.exists())
print("Loading official IndicLID-BERT checkpoint...")

model = torch.load(
    checkpoint,
    map_location="cpu",
    weights_only=False
)

print("Checkpoint loaded successfully!")
print("Model type:", type(model))
print("Has eval:", hasattr(model, "eval"))
print("Has config:", hasattr(model, "config"))

model.eval()

if hasattr(model, "config"):
    print("Number of labels:", model.config.num_labels)

del model
print("Checkpoint compatibility test completed.")
