"""Wide & Deep classifier for the purchase experiment's numeric features."""
from copy import deepcopy

import numpy as np
import torch
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch import nn


class WideDeep(nn.Module):
    def __init__(self, n_features):
        super().__init__()
        self.wide = nn.Linear(n_features + 3, 1)
        self.deep = nn.Sequential(
            nn.Linear(n_features, 64), nn.ReLU(), nn.Dropout(0.1),
            nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1),
        )

    def forward(self, features, crosses):
        return (self.wide(torch.cat((features, crosses), dim=1)) + self.deep(features)).squeeze(1)


class WideDeepClassifier(ClassifierMixin, BaseEstimator):
    CROSS_FEATURES = (
        ('user_pv_item', 'user_cart_item'),
        ('user_pv_item', 'user_fav_item'),
        ('user_pv_item', 'user_cat_pv'),
    )

    def __init__(self, random_state=42, max_epochs=60, patience=8, device='cpu'):
        self.random_state = random_state
        self.max_epochs = max_epochs
        self.patience = patience
        self.device = device

    def _inputs(self, X):
        counts = np.log1p(X.to_numpy(dtype=np.float32))
        crosses = np.column_stack([
            counts[:, X.columns.get_loc(left)] * counts[:, X.columns.get_loc(right)]
            for left, right in self.CROSS_FEATURES
        ])
        return counts, crosses

    def _tensors(self, counts, crosses):
        return tuple(torch.as_tensor(scaler.transform(values), device=self.device)
                     for scaler, values in zip(self.scalers_, (counts, crosses)))

    def fit(self, X, y):
        torch.manual_seed(self.random_state)
        self.classes_ = np.array([0, 1])
        train, valid = train_test_split(
            np.arange(len(X)), test_size=0.15, stratify=y, random_state=self.random_state
        )
        counts, crosses = self._inputs(X)
        self.scalers_ = tuple(StandardScaler().fit(values[train]) for values in (counts, crosses))
        features, crosses = self._tensors(counts, crosses)
        target = torch.as_tensor(np.asarray(y, dtype=np.float32), device=self.device)
        train_indices = torch.as_tensor(train, device=self.device)
        valid_indices = torch.as_tensor(valid, device=self.device)
        self.model_ = WideDeep(X.shape[1]).to(self.device)
        optimizer = torch.optim.AdamW(self.model_.parameters(), lr=0.002)
        loss_fn = nn.BCEWithLogitsLoss()
        best_auc = -np.inf
        for epoch in range(1, self.max_epochs + 1):
            self.model_.train()
            order = train_indices[torch.randperm(len(train), device=self.device)]
            for batch in order.split(1024):
                optimizer.zero_grad()
                loss = loss_fn(self.model_(features[batch], crosses[batch]), target[batch])
                loss.backward()
                optimizer.step()
            self.model_.eval()
            with torch.inference_mode():
                logits = self.model_(features[valid_indices], crosses[valid_indices]).cpu().numpy()
            auc = roc_auc_score(np.asarray(y)[valid], logits)
            if auc > best_auc:
                best_auc = auc
                best_state = deepcopy(self.model_.state_dict())
                self.best_epoch_ = epoch
            if epoch - self.best_epoch_ >= self.patience:
                break
        self.model_.load_state_dict(best_state)
        self.validation_auc_ = best_auc
        return self

    def predict_proba(self, X):
        with torch.inference_mode():
            prob = self.model_(*self._tensors(*self._inputs(X))).sigmoid().cpu().numpy()
        return np.column_stack([1 - prob, prob])

    def predict(self, X):
        return self.classes_[(self.predict_proba(X)[:, 1] >= 0.5).astype(int)]
