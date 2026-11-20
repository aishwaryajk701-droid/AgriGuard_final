import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import datasets, transforms
from torchvision.models import efficientnet_v2_s, EfficientNet_V2_S_Weights
from torch.utils.data import DataLoader
import gc

# 1. Setup Data
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

dataset = datasets.ImageFolder(r'D:\AgriGuard_Final_Training_Data', transform=transform)

# 🚨 LOW MEMORY FIX 1: Tiny batch size of 2
dataloader = DataLoader(dataset, batch_size=2, shuffle=True)

# 2. Load Advanced EfficientNetV2 Model
model = efficientnet_v2_s(weights=EfficientNet_V2_S_Weights.DEFAULT)

# 🚨 LOW MEMORY FIX 2: "Freeze" all the heavy base layers so they don't consume RAM
for param in model.parameters():
    param.requires_grad = False

# Replace the final layer (PyTorch automatically sets requires_grad=True for new layers)
model.classifier[1] = nn.Linear(model.classifier[1].in_features, len(dataset.classes))

# 3. Train Model 
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
criterion = nn.CrossEntropyLoss()

# 🚨 LOW MEMORY FIX 3: Only pass the tiny final layer to the optimizer, ignoring the rest!
optimizer = optim.Adam(model.classifier.parameters(), lr=0.001)

print("Starting Training (Low Memory Mode)...")
total_batches = len(dataloader)

for epoch in range(10): 
    model.train()
    
    for batch_idx, (images, labels) in enumerate(dataloader):
        images, labels = images.to(device), labels.to(device)
        
        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()
        
        # 🚨 LOW MEMORY FIX 4: Delete temporary variables instantly to free RAM
        loss_val = loss.item()
        del images, labels, outputs, loss
        
        if batch_idx % 10 == 0:
            print(f"Epoch {epoch+1}/10 | Batch {batch_idx}/{total_batches} | Loss: {loss_val:.4f}")
            
    print(f"✅ Epoch {epoch+1} Complete\n")
    # Force Python to empty the garbage bin after every epoch
    gc.collect()

# 4. Save the New Weights
torch.save(model.state_dict(), 'efficientnet_seed_model.pth')
print("Model saved as efficientnet_seed_model.pth")