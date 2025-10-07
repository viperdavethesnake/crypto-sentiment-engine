"""
LSTM Signal Generator

This module implements an LSTM neural network for predicting cryptocurrency
price direction (Up/Down) based on sentiment and technical features.
"""

import torch
import torch.nn as nn
import numpy as np
import pandas as pd
from typing import Tuple, Dict, Optional
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
import logging
import os

logger = logging.getLogger(__name__)


class LSTMModel(nn.Module):
    """
    LSTM neural network for binary classification (Up/Down prediction).
    """
    
    def __init__(self, input_dim: int, hidden_dim: int = 64, num_layers: int = 2, dropout: float = 0.2):
        """
        Initialize the LSTM model.
        
        Args:
            input_dim: Number of input features
            hidden_dim: Number of hidden units in LSTM
            num_layers: Number of LSTM layers
            dropout: Dropout rate for regularization
        """
        super(LSTMModel, self).__init__()
        
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(
            input_dim,
            hidden_dim,
            num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        self.fc1 = nn.Linear(hidden_dim, 32)
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(dropout)
        self.fc2 = nn.Linear(32, 2)  # Binary classification: Up or Down
        
    def forward(self, x):
        """
        Forward pass through the network.
        
        Args:
            x: Input tensor of shape (batch_size, seq_length, input_dim)
            
        Returns:
            Output predictions (logits)
        """
        # LSTM layer
        lstm_out, (h_n, c_n) = self.lstm(x)
        
        # Take the output from the last time step
        last_output = lstm_out[:, -1, :]
        
        # Fully connected layers
        out = self.fc1(last_output)
        out = self.relu(out)
        out = self.dropout(out)
        out = self.fc2(out)
        
        return out


class LSTMSignalGenerator:
    """
    Manages LSTM model training and prediction for crypto price signals.
    """
    
    def __init__(self, sequence_length: int = 12, hidden_dim: int = 64, num_layers: int = 2):
        """
        Initialize the LSTM Signal Generator.
        
        Args:
            sequence_length: Number of time steps to use for prediction
            hidden_dim: Number of hidden units in LSTM
            num_layers: Number of LSTM layers
        """
        self.sequence_length = sequence_length
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.model = None
        self.scaler = MinMaxScaler()
        self.feature_columns = None
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        logger.info(f"LSTM Signal Generator initialized on {self.device}")
    
    def _prepare_sequences(self, features_df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepare sequences for LSTM training.
        
        Args:
            features_df: DataFrame with features and price data
            
        Returns:
            Tuple of (X, y) where X is sequences and y is labels
        """
        # Identify feature columns (exclude timestamp and asset)
        self.feature_columns = [col for col in features_df.columns 
                                if col not in ['timestamp', 'asset', 'price']]
        
        # Scale features
        features = features_df[self.feature_columns].values
        scaled_features = self.scaler.fit_transform(features)
        
        # Create labels: 1 if price goes up in next 48h, 0 otherwise
        # For now, use price_momentum_48h shifted
        if 'price_momentum_48h' in features_df.columns:
            # Shift to get future price change
            future_change = features_df['price_momentum_48h'].shift(-12).fillna(0)
            labels = (future_change > 0).astype(int).values
        else:
            # Try to get real price data to create proper labels
            logger.warning("No price_momentum_48h found, attempting to get real price data")
            try:
                from data_collectors.multi_source_price_manager import MultiSourcePriceManager
                
                # Initialize multi-source price manager
                config_path = os.path.join(os.path.dirname(__file__), '..', 'price_sources_config.json')
                price_manager = MultiSourcePriceManager(config_file=config_path)
                
                # Get real price data for Bitcoin (default asset for labels)
                price_data, metadata = price_manager.get_historical_data(
                    symbol='Bitcoin',
                    days=30,
                    interval='4h',
                    validate=True
                )
                
                logger.info(f"Retrieved price data from {metadata['primary_source']} for label creation")
                
                if not price_data.empty and len(price_data) >= len(features_df):
                    # Calculate real price momentum
                    price_data = price_data.tail(len(features_df)).reset_index(drop=True)
                    price_momentum = price_data['close'].pct_change(12)  # 48-hour momentum
                    future_change = price_momentum.shift(-12).fillna(0)
                    labels = (future_change > 0).astype(int).values
                    logger.info("Created labels from validated real price data")
                else:
                    raise Exception("Insufficient real price data")
                    
            except Exception as e:
                logger.error(f"Failed to get real price data for labels: {e}")
                logger.critical("CANNOT CREATE VALID LABELS WITHOUT REAL PRICE DATA - SYSTEM WILL NOT PROCEED")
                raise ValueError(f"Unable to create prediction labels without real market data: {e}. System cannot proceed with fake labels.")
        
        # Create sequences
        X, y = [], []
        for i in range(len(scaled_features) - self.sequence_length):
            X.append(scaled_features[i:i + self.sequence_length])
            y.append(labels[i + self.sequence_length])
        
        return np.array(X), np.array(y)
    
    def train_model(self, features_df: pd.DataFrame = None, epochs: int = 50, batch_size: int = 32, 
                   learning_rate: float = 0.001, parquet_path: str = None) -> Dict[str, float]:
        """
        Train the LSTM model on feature data.
        
        Can load features from either a DataFrame or a Parquet file for faster I/O.
        
        Args:
            features_df: DataFrame with features from prepare_lstm_features (optional if parquet_path provided)
            epochs: Number of training epochs
            batch_size: Batch size for training
            learning_rate: Learning rate for optimizer
            parquet_path: Optional path to Parquet file for fast loading
            
        Returns:
            Dictionary with training metrics
        """
        # Load from Parquet if path provided
        if parquet_path and features_df is None:
            logger.info(f"Loading features from Parquet: {parquet_path}")
            features_df = pd.read_parquet(parquet_path, engine='fastparquet')
        
        if features_df is None or features_df.empty:
            logger.error("No features provided for training")
            return {'error': 'No features provided'}
        
        logger.info("Preparing training data...")
        X, y = self._prepare_sequences(features_df)
        
        if len(X) < 10:
            logger.error("Insufficient data for training")
            return {'error': 'Insufficient data'}
        
        # Split into train and validation sets
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Convert to PyTorch tensors
        X_train_tensor = torch.FloatTensor(X_train).to(self.device)
        y_train_tensor = torch.LongTensor(y_train).to(self.device)
        X_val_tensor = torch.FloatTensor(X_val).to(self.device)
        y_val_tensor = torch.LongTensor(y_val).to(self.device)
        
        # Initialize model
        input_dim = X_train.shape[2]
        self.model = LSTMModel(input_dim, self.hidden_dim, self.num_layers).to(self.device)
        
        # Loss and optimizer
        criterion = nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=learning_rate)
        
        logger.info(f"Training LSTM model for {epochs} epochs...")
        
        # Training loop
        best_val_acc = 0.0
        for epoch in range(epochs):
            self.model.train()
            
            # Mini-batch training
            total_loss = 0
            correct = 0
            total = 0
            
            for i in range(0, len(X_train_tensor), batch_size):
                batch_X = X_train_tensor[i:i + batch_size]
                batch_y = y_train_tensor[i:i + batch_size]
                
                # Forward pass
                outputs = self.model(batch_X)
                loss = criterion(outputs, batch_y)
                
                # Backward pass
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                
                total_loss += loss.item()
                _, predicted = torch.max(outputs.data, 1)
                total += batch_y.size(0)
                correct += (predicted == batch_y).sum().item()
            
            train_acc = 100 * correct / total
            
            # Validation
            self.model.eval()
            with torch.no_grad():
                val_outputs = self.model(X_val_tensor)
                val_loss = criterion(val_outputs, y_val_tensor)
                _, val_predicted = torch.max(val_outputs.data, 1)
                val_acc = 100 * (val_predicted == y_val_tensor).sum().item() / len(y_val_tensor)
            
            if val_acc > best_val_acc:
                best_val_acc = val_acc
            
            if (epoch + 1) % 10 == 0:
                logger.info(f"Epoch [{epoch+1}/{epochs}], Loss: {total_loss:.4f}, "
                          f"Train Acc: {train_acc:.2f}%, Val Acc: {val_acc:.2f}%")
        
        logger.info(f"Training completed. Best validation accuracy: {best_val_acc:.2f}%")
        
        return {
            'best_val_accuracy': best_val_acc,
            'final_train_accuracy': train_acc,
            'final_val_accuracy': val_acc
        }
    
    def predict_signal(self, latest_features: pd.DataFrame) -> Dict[str, any]:
        """
        Predict price direction for the next 48 hours.
        
        Args:
            latest_features: DataFrame with latest feature data
            
        Returns:
            Dictionary with prediction and confidence
        """
        if self.model is None:
            logger.error("Model not trained yet")
            return {'prediction': 'Unknown', 'confidence': 0.0, 'error': 'Model not trained'}
        
        try:
            # Prepare features
            features = latest_features[self.feature_columns].values
            scaled_features = self.scaler.transform(features)
            
            # Take last sequence_length rows
            if len(scaled_features) < self.sequence_length:
                logger.warning(f"Insufficient data for prediction, padding with zeros")
                padding = np.zeros((self.sequence_length - len(scaled_features), scaled_features.shape[1]))
                scaled_features = np.vstack([padding, scaled_features])
            
            sequence = scaled_features[-self.sequence_length:]
            sequence_tensor = torch.FloatTensor(sequence).unsqueeze(0).to(self.device)
            
            # Predict
            self.model.eval()
            with torch.no_grad():
                output = self.model(sequence_tensor)
                probabilities = torch.softmax(output, dim=1)
                confidence, predicted = torch.max(probabilities, 1)
            
            prediction = 'Up' if predicted.item() == 1 else 'Down'
            confidence_score = confidence.item()
            
            return {
                'prediction': prediction,
                'confidence': confidence_score,
                'probabilities': {
                    'down': probabilities[0][0].item(),
                    'up': probabilities[0][1].item()
                }
            }
            
        except Exception as e:
            logger.error(f"Error during prediction: {e}")
            return {'prediction': 'Unknown', 'confidence': 0.0, 'error': str(e)}
    
    def save_model(self, path: str = "models/lstm_signal_model.pth"):
        """
        Save the trained model to disk.
        
        Args:
            path: Path to save the model
        """
        if self.model is None:
            logger.error("No model to save")
            return
        
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'scaler': self.scaler,
            'feature_columns': self.feature_columns,
            'sequence_length': self.sequence_length,
            'hidden_dim': self.hidden_dim,
            'num_layers': self.num_layers
        }, path)
        
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str = "models/lstm_signal_model.pth"):
        """
        Load a trained model from disk.
        
        Args:
            path: Path to the saved model
        """
        if not os.path.exists(path):
            logger.error(f"Model file not found: {path}")
            return
        
        checkpoint = torch.load(path, map_location=self.device)
        
        self.scaler = checkpoint['scaler']
        self.feature_columns = checkpoint['feature_columns']
        self.sequence_length = checkpoint['sequence_length']
        self.hidden_dim = checkpoint['hidden_dim']
        self.num_layers = checkpoint['num_layers']
        
        input_dim = len(self.feature_columns)
        self.model = LSTMModel(input_dim, self.hidden_dim, self.num_layers).to(self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.eval()
        
        logger.info(f"Model loaded from {path}")

