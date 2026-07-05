"""
Backtesting and trading simulation for BANKNIFTY predictions
"""
import pandas as pd
import numpy as np
from train_model import BankNiftyPredictor
import warnings
warnings.filterwarnings('ignore')

class BacktestEngine:
    """Simulate trading with model predictions"""
    
    def __init__(self, initial_capital=100000, position_size=1):
        """
        Args:
            initial_capital: Starting capital for backtesting
            position_size: Number of contracts per trade
        """
        self.initial_capital = initial_capital
        self.position_size = position_size
        self.trades = []
        self.capital = initial_capital
    
    def run_backtest(self, df, predictions, probabilities, 
                     confidence_threshold=0.55, stop_loss_pct=0.5, take_profit_pct=1.0):
        """
        Simulate trades based on predictions
        
        Args:
            df: DataFrame with OHLCV data
            predictions: Binary predictions (0/1)
            probabilities: Prediction probabilities
            confidence_threshold: Only trade if confidence > threshold
            stop_loss_pct: Stop loss percentage
            take_profit_pct: Take profit percentage
        """
        
        pnl = []
        trades_executed = 0
        winning_trades = 0
        
        for i in range(len(df) - 1):
            current_price = df['Close'].iloc[i]
            next_price = df['Close'].iloc[i + 1]
            prediction = predictions[i]
            probability = probabilities[i]
            confidence = max(probability, 1 - probability)
            
            # Skip if confidence too low
            if confidence < confidence_threshold:
                pnl.append(0)
                continue
            
            # Long trade
            if prediction == 1:  # UP signal
                entry_price = current_price
                exit_price = next_price
                
                # Check stop loss and take profit
                high = df['High'].iloc[i + 1]
                low = df['Low'].iloc[i + 1]
                
                sl_price = entry_price * (1 - stop_loss_pct / 100)
                tp_price = entry_price * (1 + take_profit_pct / 100)
                
                if low <= sl_price:
                    exit_price = sl_price
                elif high >= tp_price:
                    exit_price = tp_price
                
                # Calculate P&L
                trade_pnl = (exit_price - entry_price) * self.position_size
                pnl.append(trade_pnl)
                
                if trade_pnl > 0:
                    winning_trades += 1
                
                trades_executed += 1
                
                self.trades.append({
                    'index': i,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'direction': 'LONG',
                    'pnl': trade_pnl,
                    'confidence': confidence
                })
            
            # Short trade
            elif prediction == 0:  # DOWN signal
                entry_price = current_price
                
                sl_price = entry_price * (1 + stop_loss_pct / 100)
                tp_price = entry_price * (1 - take_profit_pct / 100)
                
                high = df['High'].iloc[i + 1]
                low = df['Low'].iloc[i + 1]
                
                if high >= sl_price:
                    exit_price = sl_price
                elif low <= tp_price:
                    exit_price = tp_price
                else:
                    exit_price = df['Close'].iloc[i + 1]
                
                trade_pnl = (entry_price - exit_price) * self.position_size
                pnl.append(trade_pnl)
                
                if trade_pnl > 0:
                    winning_trades += 1
                
                trades_executed += 1
                
                self.trades.append({
                    'index': i,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'direction': 'SHORT',
                    'pnl': trade_pnl,
                    'confidence': confidence
                })
        
        # Calculate metrics
        total_pnl = sum(pnl)
        self.capital = self.initial_capital + total_pnl
        
        trades_df = pd.DataFrame(self.trades) if self.trades else None
        
        return self._calculate_metrics(total_pnl, trades_executed, winning_trades, trades_df)
    
    def _calculate_metrics(self, total_pnl, trades_executed, winning_trades, trades_df):
        """Calculate trading metrics"""
        
        metrics = {
            'Total Trades': trades_executed,
            'Winning Trades': winning_trades,
            'Losing Trades': trades_executed - winning_trades,
            'Win Rate (%)': (winning_trades / trades_executed * 100) if trades_executed > 0 else 0,
            'Total P&L': total_pnl,
            'Final Capital': self.capital,
            'Return (%)': (total_pnl / self.initial_capital * 100),
            'Avg P&L per Trade': (total_pnl / trades_executed) if trades_executed > 0 else 0,
        }
        
        if trades_df is not None and len(trades_df) > 0:
            profitable_pnl = trades_df[trades_df['pnl'] > 0]['pnl'].sum()
            losing_pnl = abs(trades_df[trades_df['pnl'] < 0]['pnl'].sum())
            
            metrics['Profit Factor'] = (profitable_pnl / losing_pnl) if losing_pnl > 0 else profitable_pnl
            metrics['Avg Win'] = trades_df[trades_df['pnl'] > 0]['pnl'].mean() if (trades_df['pnl'] > 0).any() else 0
            metrics['Avg Loss'] = trades_df[trades_df['pnl'] < 0]['pnl'].mean() if (trades_df['pnl'] < 0).any() else 0
        
        return metrics

def print_backtest_report(metrics):
    """Print detailed backtest report"""
    
    print(f"\n{'='*60}")
    print(f"📊 BACKTEST REPORT")
    print(f"{'='*60}")
    print(f"Total Trades:          {metrics['Total Trades']}")
    print(f"Winning Trades:        {metrics['Winning Trades']}")
    print(f"Losing Trades:         {metrics['Losing Trades']}")
    print(f"Win Rate:              {metrics['Win Rate (%)']:.2f}%")
    print(f"\nProfit Factor:         {metrics.get('Profit Factor', 'N/A')}")
    print(f"Avg Win:               {metrics.get('Avg Win', 'N/A')}")
    print(f"Avg Loss:              {metrics.get('Avg Loss', 'N/A')}")
    print(f"\nTotal P&L:             ₹{metrics['Total P&L']:.2f}")
    print(f"Initial Capital:       ₹{metrics.get('Initial Capital', 'N/A')}")
    print(f"Final Capital:         ₹{metrics['Final Capital']:.2f}")
    print(f"Return (%):            {metrics['Return (%)']:.2f}%")
    print(f"Avg P&L per Trade:     ₹{metrics['Avg P&L per Trade']:.2f}")
    print(f"{'='*60}")

def backtest_predictions(test_df, feature_cols, model_path='models/banknifty_xgb.pkl'):
    """
    Full backtesting pipeline
    
    Args:
        test_df: Test set DataFrame
        feature_cols: Feature column names
        model_path: Path to saved model
    """
    
    # Load model
    predictor = BankNiftyPredictor('banknifty_xgb')
    predictor.feature_cols = feature_cols
    predictor.load_model()
    
    # Get predictions
    X_test = test_df[feature_cols].values
    predictions = predictor.predict(X_test)
    probabilities = predictor.predict_proba(X_test)[:, 1]
    
    # Run backtest
    engine = BacktestEngine(initial_capital=100000, position_size=1)
    metrics = engine.run_backtest(
        test_df,
        predictions,
        probabilities,
        confidence_threshold=0.55,
        stop_loss_pct=0.5,
        take_profit_pct=1.0
    )
    
    # Add initial capital to metrics
    metrics['Initial Capital'] = engine.initial_capital
    
    # Print report
    print_backtest_report(metrics)
    
    return engine, metrics

def main():
    """Main backtesting pipeline"""
    
    try:
        # Load features
        df = pd.read_csv('data/banknifty_features.csv', index_col=0)
        print(f"✅ Loaded {len(df)} samples")
    except FileNotFoundError:
        print("❌ Features file not found. Run feature_engineering.py first")
        return
    
    # Get feature columns
    feature_cols = [col for col in df.columns 
                   if col not in ['Open', 'High', 'Low', 'Close', 'Volume', 'Target']]
    
    # Split test set
    n = len(df)
    test_start = int(n * 0.7)  # Last 30% for backtest
    test_df = df.iloc[test_start:].reset_index(drop=True)
    
    print(f"\n🔍 Backtesting on {len(test_df)} samples")
    
    # Run backtest
    engine, metrics = backtest_predictions(test_df, feature_cols)

if __name__ == "__main__":
    main()
