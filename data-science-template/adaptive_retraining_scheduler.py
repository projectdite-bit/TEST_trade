"""
ADAPTIVE RETRAINING SCHEDULER
Intelligent model retraining for paper & live trading

Features:
- Weekly retraining during paper trading (Weeks 1-2)
- Weekly retraining during initial live trading (Weeks 3-4)
- Monthly retraining after stabilization (Week 5+)
- Event-based emergency retraining (accuracy drops)
- Automatic performance tracking
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pickle
import warnings
warnings.filterwarnings('ignore')

class AdaptiveRetainingScheduler:
    """Manages intelligent model retraining schedules"""
    
    def __init__(self, mode='PAPER_TRADING'):
        """
        Initialize retraining scheduler
        
        Args:
            mode: 'PAPER_TRADING' | 'INITIAL_LIVE' | 'OPTIMIZED' | 'ADAPTIVE'
        """
        self.mode = mode
        self.start_time = datetime.now()
        self.last_retrain_time = datetime.now()
        self.retraining_history = []
        self.performance_history = []
        
        # Retraining schedule based on mode
        self.schedule = self._get_retraining_schedule()
        
        print(f"\n{'='*70}")
        print(f"🔄 ADAPTIVE RETRAINING SCHEDULER")
        print(f"{'='*70}")
        print(f"Mode: {mode}")
        print(f"Started: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Schedule: {self.schedule['frequency']}")
        print(f"Retrain Day: {self.schedule['day']}")
        print(f"Next Retrain: {self._get_next_retrain_date()}")
        print(f"{'='*70}")
    
    def _get_retraining_schedule(self):
        """Get appropriate retraining schedule based on mode"""
        schedules = {
            'PAPER_TRADING': {
                'frequency': 'WEEKLY',
                'day': 'FRIDAY',
                'hours': 15,  # 3 PM
                'minutes': 30,
                'reason': 'Stabilize with weekly patterns',
                'min_candles': 390,  # ~5 days of 5-min candles
            },
            'INITIAL_LIVE': {
                'frequency': 'WEEKLY',
                'day': 'FRIDAY',
                'hours': 15,
                'minutes': 30,
                'reason': 'Adapt gradually to market changes',
                'min_candles': 390,
            },
            'OPTIMIZED': {
                'frequency': 'MONTHLY',
                'day': '1st',
                'hours': 17,
                'minutes': 0,
                'reason': 'Stable monthly patterns',
                'min_candles': 1560,  # ~20 trading days
            },
            'ADAPTIVE': {
                'frequency': 'HYBRID',
                'day': 'FRIDAY',
                'hours': 15,
                'minutes': 30,
                'reason': 'Weekly + Event-based retraining',
                'min_candles': 390,
            },
        }
        
        return schedules.get(self.mode, schedules['PAPER_TRADING'])
    
    def _get_next_retrain_date(self):
        """Calculate next retraining datetime"""
        today = datetime.now()
        
        if self.schedule['frequency'] == 'WEEKLY':
            # Next Friday
            days_to_friday = (4 - today.weekday()) % 7
            if days_to_friday == 0 and today.hour < self.schedule['hours']:
                # Today is Friday before retraining time
                next_date = today.replace(
                    hour=self.schedule['hours'],
                    minute=self.schedule['minutes'],
                    second=0
                )
            else:
                next_date = today + timedelta(days=days_to_friday)
                next_date = next_date.replace(
                    hour=self.schedule['hours'],
                    minute=self.schedule['minutes'],
                    second=0
                )
        
        elif self.schedule['frequency'] == 'MONTHLY':
            # 1st of next month
            if today.day == 1 and today.hour < self.schedule['hours']:
                next_date = today.replace(
                    hour=self.schedule['hours'],
                    minute=self.schedule['minutes'],
                    second=0
                )
            else:
                next_month = today.replace(day=1) + timedelta(days=32)
                next_date = next_month.replace(day=1)
                next_date = next_date.replace(
                    hour=self.schedule['hours'],
                    minute=self.schedule['minutes'],
                    second=0
                )
        
        else:
            next_date = today + timedelta(days=7)
        
        return next_date.strftime('%Y-%m-%d %H:%M:%S')
    
    def should_retrain_now(self, current_time=None, force=False):
        """
        Check if model should be retrained now
        
        Args:
            current_time: datetime to check (default: now)
            force: Force retrain regardless of schedule
            
        Returns:
            bool: True if should retrain
        """
        if force:
            return True
        
        current_time = current_time or datetime.now()
        
        if self.schedule['frequency'] == 'WEEKLY':
            # Friday 3:30 PM
            days_since_last = (current_time - self.last_retrain_time).days
            is_friday = current_time.weekday() == 4
            is_time = current_time.hour >= self.schedule['hours']
            
            should_retrain = days_since_last >= 7 and is_friday and is_time
        
        elif self.schedule['frequency'] == 'MONTHLY':
            # 1st of month 5:00 PM
            days_since_last = (current_time - self.last_retrain_time).days
            is_first = current_time.day == 1
            is_time = current_time.hour >= self.schedule['hours']
            
            should_retrain = days_since_last >= 30 and is_first and is_time
        
        else:
            should_retrain = False
        
        return should_retrain
    
    def should_retrain_on_event(self, current_accuracy, baseline_accuracy=0.60):
        """
        Emergency retrain if accuracy drops significantly
        
        Args:
            current_accuracy: Current model accuracy
            baseline_accuracy: Minimum acceptable accuracy (default 60%)
            
        Returns:
            dict: {should_retrain, reason, severity}
        """
        # Get recent average accuracy
        if len(self.performance_history) < 5:
            return {
                'should_retrain': False,
                'reason': 'Not enough history for event-based trigger',
                'severity': 'LOW'
            }
        
        recent_accuracy = np.mean([p['accuracy'] for p in self.performance_history[-5:]])
        
        # Trigger 1: Accuracy drops by >5% in 1 trade
        if current_accuracy < (recent_accuracy - 0.05):
            return {
                'should_retrain': True,
                'reason': f'Accuracy dropped {(recent_accuracy - current_accuracy)*100:.1f}%',
                'severity': 'CRITICAL',
                'drop_pct': (recent_accuracy - current_accuracy) * 100
            }
        
        # Trigger 2: Accuracy below minimum threshold
        if current_accuracy < baseline_accuracy:
            return {
                'should_retrain': True,
                'reason': f'Accuracy {current_accuracy*100:.1f}% below baseline {baseline_accuracy*100:.0f}%',
                'severity': 'HIGH',
                'current': current_accuracy,
                'baseline': baseline_accuracy
            }
        
        # Trigger 3: Consistent downtrend
        if len(self.performance_history) >= 3:
            recent_3 = [p['accuracy'] for p in self.performance_history[-3:]]
            if recent_3[0] > recent_3[1] > recent_3[2]:  # Downtrend
                return {
                    'should_retrain': True,
                    'reason': f'Accuracy trending down: {[f"{x*100:.1f}%" for x in recent_3]}',
                    'severity': 'MEDIUM',
                    'trend': recent_3
                }
        
        return {
            'should_retrain': False,
            'reason': 'Model performing normally',
            'severity': 'LOW'
        }
    
    def log_retraining(self, reason='scheduled', accuracy_before=None, accuracy_after=None):
        """Log a retraining event"""
        event = {
            'timestamp': datetime.now(),
            'reason': reason,
            'mode': self.mode,
            'accuracy_before': accuracy_before,
            'accuracy_after': accuracy_after,
            'improvement': accuracy_after - accuracy_before if accuracy_after and accuracy_before else None,
            'days_since_start': (datetime.now() - self.start_time).days,
        }
        
        self.retraining_history.append(event)
        self.last_retrain_time = datetime.now()
        
        print(f"\n📊 RETRAINING LOGGED")
        print(f"   Reason: {reason}")
        if accuracy_before and accuracy_after:
            improvement = (accuracy_after - accuracy_before) * 100
            print(f"   Accuracy: {accuracy_before*100:.1f}% → {accuracy_after*100:.1f}% (±{improvement:+.1f}%)")
        print(f"   Next Retrain: {self._get_next_retrain_date()}")
    
    def log_performance(self, accuracy, trades_completed, win_rate):
        """Log performance metrics"""
        metric = {
            'timestamp': datetime.now(),
            'accuracy': accuracy,
            'trades': trades_completed,
            'win_rate': win_rate,
            'days_since_start': (datetime.now() - self.start_time).days,
        }
        
        self.performance_history.append(metric)
        
        return metric
    
    def get_retraining_status(self):
        """Get current retraining status"""
        days_in_mode = (datetime.now() - self.start_time).days
        
        status = {
            'mode': self.mode,
            'frequency': self.schedule['frequency'],
            'days_active': days_in_mode,
            'retrains_completed': len(self.retraining_history),
            'last_retrain': self.last_retrain_time.strftime('%Y-%m-%d %H:%M:%S'),
            'next_retrain': self._get_next_retrain_date(),
            'should_retrain_now': self.should_retrain_now(),
            'total_trades_evaluated': sum([p['trades'] for p in self.performance_history]),
            'avg_accuracy': np.mean([p['accuracy'] for p in self.performance_history]) if self.performance_history else 0,
        }
        
        return status
    
    def get_recommendation(self):
        """Get retraining recommendation based on current state"""
        days_in_mode = (datetime.now() - self.start_time).days
        
        if self.mode == 'PAPER_TRADING':
            if days_in_mode < 7:
                return "🟡 WEEK 1: Collecting baseline performance data"
            elif days_in_mode < 14:
                return "🟡 WEEK 2: Second weekly retrain - Monitor for improvements"
            else:
                return "🟢 READY FOR INITIAL LIVE: Paper trading validation complete"
        
        elif self.mode == 'INITIAL_LIVE':
            if days_in_mode < 7:
                return "🟡 WEEK 3: First week on live - Weekly retrain enabled"
            elif days_in_mode < 14:
                return "🟡 WEEK 4: Second week on live - Monitor live performance"
            else:
                return "🟢 READY FOR OPTIMIZED MODE: Switch to monthly retraining"
        
        elif self.mode == 'OPTIMIZED':
            if len(self.performance_history) > 0:
                avg_acc = np.mean([p['accuracy'] for p in self.performance_history])
                if avg_acc > 0.65:
                    return "🟢 EXCELLENT: Model is stable and profitable"
                elif avg_acc > 0.55:
                    return "🟡 GOOD: Model performing adequately, monitor performance"
                else:
                    return "🔴 REVIEW NEEDED: Consider event-based retraining"
            else:
                return "🟡 OPTIMIZED MODE: Monthly retraining enabled"
        
        return "⚪ MONITORING: Standard retraining schedule active"
    
    def switch_mode(self, new_mode):
        """Switch to different retraining mode"""
        print(f"\n🔄 SWITCHING RETRAINING MODE")
        print(f"   From: {self.mode}")
        print(f"   To:   {new_mode}")
        
        self.mode = new_mode
        self.schedule = self._get_retraining_schedule()
        self.start_time = datetime.now()
        
        print(f"   New Schedule: {self.schedule['frequency']}")
        print(f"   Reason: {self.schedule['reason']}")
    
    def save_schedule(self, filepath='retraining_log.csv'):
        """Save retraining history to CSV"""
        if not self.retraining_history:
            return
        
        df = pd.DataFrame(self.retraining_history)
        df.to_csv(filepath, index=False)
        print(f"✅ Retraining schedule saved: {filepath}")
    
    def save_performance(self, filepath='performance_log.csv'):
        """Save performance history to CSV"""
        if not self.performance_history:
            return
        
        df = pd.DataFrame(self.performance_history)
        df.to_csv(filepath, index=False)
        print(f"✅ Performance log saved: {filepath}")


# === EXAMPLE USAGE ===
if __name__ == "__main__":
    print("\n" + "="*70)
    print("TESTING ADAPTIVE RETRAINING SCHEDULER")
    print("="*70)
    
    # Initialize scheduler for paper trading
    scheduler = AdaptiveRetainingScheduler(mode='PAPER_TRADING')
    
    # Simulate some performance
    for i in range(10):
        accuracy = 0.55 + np.random.randn() * 0.05
        scheduler.log_performance(
            accuracy=np.clip(accuracy, 0.45, 0.70),
            trades_completed=i+1,
            win_rate=np.clip(accuracy, 0.45, 0.70)
        )
    
    # Check status
    status = scheduler.get_retraining_status()
    print(f"\n📊 Current Status:")
    for key, value in status.items():
        print(f"   {key}: {value}")
    
    # Check recommendation
    rec = scheduler.get_recommendation()
    print(f"\n💡 Recommendation: {rec}")
    
    # Check event-based trigger
    event_check = scheduler.should_retrain_on_event(current_accuracy=0.50)
    print(f"\n🚨 Event-based Retrain Check:")
    print(f"   Should Retrain: {event_check['should_retrain']}")
    print(f"   Reason: {event_check['reason']}")
    print(f"   Severity: {event_check['severity']}")
    
    # Switch mode
    scheduler.switch_mode('INITIAL_LIVE')
    
    # Save logs
    scheduler.save_schedule()
    scheduler.save_performance()
    
    print(f"\n✅ Scheduler testing complete!")
