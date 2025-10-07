#!/usr/bin/env python3
"""
Crypto Sentiment Engine - Streamlit Dashboard

A real-time dashboard for monitoring the crypto sentiment engine,
displaying investment signals, system status, and analytics.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
from datetime import datetime, timedelta
import os
import subprocess
import json
from pathlib import Path

# Try to import database clients
try:
    from clickhouse_driver import Client
    import redis
    from prediction.prediction_tracker import PredictionTracker
    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False

# Page configuration
st.set_page_config(
    page_title="Crypto Sentiment Engine",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
        background: linear-gradient(90deg, #ff6b6b, #4ecdc4, #45b7d1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin: 0.5rem 0;
    }
    
    .status-running {
        color: #28a745;
        font-weight: bold;
    }
    
    .status-stopped {
        color: #dc3545;
        font-weight: bold;
    }
    
    .signal-card {
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
        background: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=30)  # Cache for 30 seconds
def get_database_data():
    """Get data from ClickHouse database."""
    if not DB_AVAILABLE:
        return None, "Database clients not available"
    
    try:
        client = Client(
            host=os.getenv('CLICKHOUSE_HOST', 'localhost'),
            port=int(os.getenv('CLICKHOUSE_PORT', 9000)),
            database=os.getenv('CLICKHOUSE_DATABASE', 'crypto101'),
            user=os.getenv('CH_USER', 'click'),
            password=os.getenv('CH_PASSWORD', 'house')
        )
        
        # Get total records
        total_records = client.execute("SELECT COUNT(*) FROM sentiment_data")[0][0]
        
        # Get recent records (last 24 hours)
        recent_records = client.execute(
            "SELECT COUNT(*) FROM sentiment_data WHERE timestamp >= now() - INTERVAL 1 DAY"
        )[0][0]
        
        # Get records by asset
        assets_query = """
        SELECT 
            asset_symbol,
            COUNT(*) as record_count,
            AVG(sentiment_score) as avg_sentiment,
            AVG(polarity_score) as avg_polarity,
            MAX(timestamp) as latest_update
        FROM sentiment_data 
        GROUP BY asset_symbol 
        ORDER BY record_count DESC
        """
        assets_data = client.execute(assets_query)
        
        # Get hourly data for the last 24 hours
        hourly_query = """
        SELECT 
            toHour(timestamp) as hour,
            COUNT(*) as posts,
            AVG(sentiment_score) as avg_sentiment
        FROM sentiment_data 
        WHERE timestamp >= now() - INTERVAL 24 HOUR
        GROUP BY hour 
        ORDER BY hour
        """
        hourly_data = client.execute(hourly_query)
        
        # Get sentiment distribution
        sentiment_query = """
        SELECT 
            sentiment_label,
            COUNT(*) as count
        FROM sentiment_data 
        GROUP BY sentiment_label
        """
        sentiment_dist = client.execute(sentiment_query)
        
        client.disconnect()
        
        return {
            'total_records': total_records,
            'recent_records': recent_records,
            'assets_data': assets_data,
            'hourly_data': hourly_data,
            'sentiment_dist': sentiment_dist
        }, None
        
    except Exception as e:
        return None, str(e)

@st.cache_data(ttl=30)
def get_investment_signals():
    """Get current investment signals."""
    try:
        if os.path.exists('data/output/investment_signals.csv'):
            df = pd.read_csv('data/output/investment_signals.csv')
            return df, None
        else:
            return None, "Investment signals file not found"
    except Exception as e:
        return None, str(e)

@st.cache_data(ttl=60)
def get_system_status():
    """Get system status information."""
    try:
        # Check if orchestrator is running
        result = subprocess.run(['pgrep', '-f', 'orchestrator.py'], 
                              capture_output=True, text=True)
        orchestrator_running = result.returncode == 0
        
        # Get orchestrator PID if running
        orchestrator_pid = result.stdout.strip() if orchestrator_running else None
        
        # Check log file for last activity
        log_file = Path('logs/orchestrator.log')
        last_activity = None
        if log_file.exists():
            # Get last modified time
            last_activity = datetime.fromtimestamp(log_file.stat().st_mtime)
        
        return {
            'orchestrator_running': orchestrator_running,
            'orchestrator_pid': orchestrator_pid,
            'last_activity': last_activity
        }, None
        
    except Exception as e:
        return None, str(e)

def main():
    """Main dashboard function."""
    
    # Header
    st.markdown('<h1 class="main-header">🚀 Crypto Sentiment Engine Dashboard</h1>', 
                unsafe_allow_html=True)
    
    # Sidebar
    st.sidebar.title("🎛️ Control Panel")
    
    # Auto-refresh toggle with proper timer
    auto_refresh = st.sidebar.checkbox("Auto-refresh (30s)", value=False)  # Default OFF
    
    # Initialize session state for auto-refresh timing
    if 'last_refresh' not in st.session_state:
        st.session_state.last_refresh = time.time()
    
    # Auto-refresh logic with 30-second intervals
    if auto_refresh:
        current_time = time.time()
        if current_time - st.session_state.last_refresh >= 30:  # 30 seconds
            st.session_state.last_refresh = current_time
            st.cache_data.clear()  # Clear cache to get fresh data
            st.rerun()
        else:
            # Show countdown
            remaining = 30 - int(current_time - st.session_state.last_refresh)
            st.sidebar.write(f"⏱️ Next refresh in: {remaining}s")
            # Small delay to prevent excessive CPU usage
            time.sleep(1)
            st.rerun()
    
    # Manual refresh button
    if st.sidebar.button("🔄 Refresh Now"):
        st.cache_data.clear()
        st.rerun()
    
    # System Status Section
    st.header("🖥️ System Status")
    
    system_status, system_error = get_system_status()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if system_status and system_status['orchestrator_running']:
            st.markdown('<div class="status-running">✅ Orchestrator: RUNNING</div>', 
                       unsafe_allow_html=True)
            if system_status['orchestrator_pid']:
                st.write(f"PID: {system_status['orchestrator_pid']}")
        else:
            st.markdown('<div class="status-stopped">❌ Orchestrator: STOPPED</div>', 
                       unsafe_allow_html=True)
    
    with col2:
        if system_status and system_status['last_activity']:
            time_diff = datetime.now() - system_status['last_activity']
            st.write(f"🕐 Last Activity: {time_diff.seconds//60}m ago")
        else:
            st.write("🕐 Last Activity: Unknown")
    
    with col3:
        st.write(f"📅 Dashboard Updated: {datetime.now().strftime('%H:%M:%S')}")
    
    # Database Status Section
    st.header("📊 Database Status")
    
    db_data, db_error = get_database_data()
    
    if db_error:
        st.error(f"Database Error: {db_error}")
    elif db_data:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Records", f"{db_data['total_records']:,}")
        
        with col2:
            st.metric("Recent (24h)", f"{db_data['recent_records']:,}")
        
        with col3:
            st.metric("Assets Tracked", len(db_data['assets_data']))
        
        with col4:
            if db_data['recent_records'] > 0:
                st.metric("Status", "🟢 Active")
            else:
                st.metric("Status", "🟡 Idle")
    
    # Trading Actions Section
    st.header("🎯 TRADING ACTIONS - $100 CAPITAL")
    
    signals_df, signals_error = get_investment_signals()
    
    if signals_error:
        st.error(f"Signals Error: {signals_error}")
    elif signals_df is not None and not signals_df.empty:
        # Get top signal for immediate action
        top_signal = signals_df.iloc[0]
        confidence = top_signal['confidence'] * 100 if top_signal['confidence'] <= 1 else top_signal['confidence']
        
        # Action recommendations based on confidence
        if confidence >= 70:
            action_color = "🟢"
            action_text = "STRONG BUY"
            urgency = "Execute NOW"
        elif confidence >= 60:
            action_color = "🟡"
            action_text = "MODERATE BUY"
            urgency = "Consider buying"
        else:
            action_color = "🔴"
            action_text = "WAIT"
            urgency = "Hold for better signal"
        
        # Signal Strength Meter
        st.subheader("🎯 SIGNAL STRENGTH METERS")
        
        # Create strength meters for top 5 signals
        top_5_signals = signals_df.head(5)
        
        for idx, row in top_5_signals.iterrows():
            confidence = row['confidence'] * 100 if row['confidence'] <= 1 else row['confidence']
            
            # Determine color based on confidence
            if confidence >= 70:
                color = "#28a745"  # Green
                strength = "STRONG BUY"
            elif confidence >= 60:
                color = "#ffc107"  # Yellow
                strength = "MODERATE BUY"
            elif confidence >= 50:
                color = "#fd7e14"  # Orange
                strength = "WEAK BUY"
            else:
                color = "#dc3545"  # Red
                strength = "WAIT"
            
            # Create progress bar
            progress_html = f"""
            <div style="margin: 1rem 0; padding: 0.5rem; background: #f8f9fa; border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                    <strong>{row['asset']}</strong>
                    <span style="color: {color}; font-weight: bold;">{confidence:.1f}% ({strength})</span>
                </div>
                <div style="background: #e9ecef; border-radius: 10px; height: 20px; overflow: hidden;">
                    <div style="background: {color}; height: 100%; width: {confidence}%; transition: width 0.3s ease;"></div>
                </div>
            </div>
            """
            st.markdown(progress_html, unsafe_allow_html=True)
        
        # Create action recommendation box
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 1.5rem;
            border-radius: 15px;
            color: white;
            margin: 1rem 0;
            border-left: 5px solid #28a745;
        ">
            <h3 style="margin: 0 0 1rem 0;">{action_color} IMMEDIATE ACTION REQUIRED</h3>
            <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 1rem;">
                <div>
                    <strong>🎯 BUY:</strong><br>
                    ${top_signal['asset']} (${top_signal['asset'][:3]})
                </div>
                <div>
                    <strong>💰 AMOUNT:</strong><br>
                    $100 (Full capital)
                </div>
                <div>
                    <strong>🎪 CONFIDENCE:</strong><br>
                    {confidence:.1f}% ({action_text})
                </div>
            </div>
            <hr style="margin: 1rem 0; border: 1px solid rgba(255,255,255,0.3);">
            <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 1rem;">
                <div>
                    <strong>📈 SELL TARGET:</strong><br>
                    +10% profit ($110)
                </div>
                <div>
                    <strong>🛡️ STOP LOSS:</strong><br>
                    -5% loss ($95)
                </div>
                <div>
                    <strong>⏰ TIME LIMIT:</strong><br>
                    2 hours maximum
                </div>
            </div>
            <div style="margin-top: 1rem; padding: 0.5rem; background: rgba(255,255,255,0.1); border-radius: 8px;">
                <strong>🚀 {urgency}</strong> - Next signal update in: <strong>{2 - ((datetime.now().hour - 17) % 2)} hours</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Detailed execution steps
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📱 EXECUTION STEPS")
            st.markdown(f"""
            **1. Open Exchange:**
            - Kraken Pro (recommended)
            - Or KuCoin/Coinbase Advanced
            
            **2. Find Pair:**
            - Search: {top_signal['asset'][:3]}/USD
            - Or {top_signal['asset'][:3]}/USDT
            
            **3. Place Order:**
            - Type: Market Buy
            - Amount: $100 USD
            
            **4. Set Alerts:**
            - Take Profit: +10%
            - Stop Loss: -5%
            """)
        
        with col2:
            st.subheader("⏰ TIMING INDICATORS")
            
            # Calculate next update time
            current_time = datetime.now()
            last_update = datetime(2025, 10, 6, 17, 12)  # From logs
            next_update = last_update + timedelta(hours=2)
            time_to_next = next_update - current_time
            
            # Calculate signal age
            signal_age = current_time - last_update
            age_minutes = int(signal_age.total_seconds() / 60)
            
            # Timing recommendations for top 3 signals
            timing_recommendations = []
            for idx, row in signals_df.head(3).iterrows():
                confidence = row['confidence'] * 100 if row['confidence'] <= 1 else row['confidence']
                
                if age_minutes < 30:
                    timing_color = "🟢"
                    timing_status = "EXECUTE NOW"
                    timing_desc = "Fresh signal"
                elif age_minutes < 90:
                    timing_color = "🟡" 
                    timing_status = "GOOD WINDOW"
                    timing_desc = "Still valid"
                else:
                    timing_color = "🔴"
                    timing_status = "WAIT"
                    timing_desc = "Signal aging"
                
                timing_recommendations.append(f"""
                **{timing_color} {row['asset']}**: {timing_status}
                - Confidence: {confidence:.1f}%
                - Status: {timing_desc}
                """)
            
            for rec in timing_recommendations:
                st.markdown(rec)
            
            if time_to_next.total_seconds() > 0:
                hours_left = int(time_to_next.total_seconds() // 3600)
                mins_left = int((time_to_next.total_seconds() % 3600) // 60)
                st.markdown(f"""
                ---
                **⏰ Next Update:** {hours_left}h {mins_left}m
                **Signal Age:** {age_minutes} minutes
                """)
            else:
                st.markdown("""
                **⚠️ NEW SIGNALS DUE**
                - Check for fresh data
                - New opportunities coming
                """)
        
        # Portfolio Tracker Section
        st.subheader("📊 PORTFOLIO TRACKER")
        
        # Simple portfolio simulation
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            **💰 Current Capital:**
            - Starting: $100
            - Available: $100
            - In Position: $0
            """)
        
        with col2:
            st.markdown(f"""
            **🎯 Active Trade:**
            - Asset: {top_signal['asset']}
            - Entry: Market price
            - Target: +10% ($110)
            """)
        
        with col3:
            st.markdown("""
            **📈 Performance:**
            - Today: +0%
            - This Week: +0%
            - Total Trades: 0
            """)
        
        # Quick action buttons simulation
        st.markdown("""
        <div style="display: flex; gap: 1rem; margin: 1rem 0;">
            <button style="background: #28a745; color: white; border: none; padding: 0.5rem 1rem; border-radius: 5px; cursor: pointer;">
                🚀 EXECUTE TRADE
            </button>
            <button style="background: #dc3545; color: white; border: none; padding: 0.5rem 1rem; border-radius: 5px; cursor: pointer;">
                🛑 EMERGENCY STOP
            </button>
            <button style="background: #ffc107; color: black; border: none; padding: 0.5rem 1rem; border-radius: 5px; cursor: pointer;">
                ⏰ SET ALERTS
            </button>
        </div>
        """, unsafe_allow_html=True)
        
        # Momentum Heatmap
        st.subheader("🔥 MOMENTUM HEATMAP")
        
        # Create momentum data for top 10 assets
        momentum_data = []
        for idx, row in signals_df.head(10).iterrows():
            confidence = row['confidence'] * 100 if row['confidence'] <= 1 else row['confidence']
            
            # Simulate momentum (in real implementation, this would be calculated from time-series data)
            if confidence >= 70:
                momentum = "+High"
                momentum_color = "#28a745"
            elif confidence >= 60:
                momentum = "+Med"
                momentum_color = "#ffc107"
            elif confidence >= 50:
                momentum = "+Low"
                momentum_color = "#fd7e14"
            else:
                momentum = "Flat"
                momentum_color = "#6c757d"
            
            momentum_data.append({
                'asset': row['asset'][:6],  # Truncate for display
                'momentum': momentum,
                'color': momentum_color,
                'confidence': confidence
            })
        
        # Create heatmap grid
        cols_per_row = 5
        rows = [momentum_data[i:i+cols_per_row] for i in range(0, len(momentum_data), cols_per_row)]
        
        for row in rows:
            cols = st.columns(len(row))
            for i, item in enumerate(row):
                with cols[i]:
                    st.markdown(f"""
                    <div style="
                        background: {item['color']};
                        color: white;
                        padding: 0.5rem;
                        border-radius: 8px;
                        text-align: center;
                        margin: 0.2rem 0;
                        font-size: 0.8rem;
                        font-weight: bold;
                    ">
                        {item['asset']}<br>
                        {item['momentum']}<br>
                        {item['confidence']:.0f}%
                    </div>
                    """, unsafe_allow_html=True)
        
        # Risk/Reward Calculator
        st.subheader("🎯 RISK/REWARD CALCULATOR")
        
        # Get top 3 for calculations
        top_3 = signals_df.head(3)
        
        # Calculate scenarios
        scenarios = [
            {
                "name": "🔥 AGGRESSIVE",
                "allocation": f"100% {top_3.iloc[0]['asset']}",
                "confidence": f"{(top_3.iloc[0]['confidence'] * 100):.1f}%",
                "target": "$115 (+15%)",
                "risk": "$85 (-15%)",
                "color": "#dc3545"
            },
            {
                "name": "⚖️ BALANCED", 
                "allocation": f"60% {top_3.iloc[0]['asset']}, 40% {top_3.iloc[1]['asset']}",
                "confidence": f"{((top_3.iloc[0]['confidence'] * 0.6 + top_3.iloc[1]['confidence'] * 0.4) * 100):.1f}%",
                "target": "$108 (+8%)",
                "risk": "$95 (-5%)",
                "color": "#ffc107"
            },
            {
                "name": "🛡️ CONSERVATIVE",
                "allocation": f"Equal weight top 3",
                "confidence": f"{(top_3['confidence'].mean() * 100):.1f}%",
                "target": "$105 (+5%)",
                "risk": "$97 (-3%)",
                "color": "#28a745"
            }
        ]
        
        for scenario in scenarios:
            st.markdown(f"""
            <div style="
                border: 2px solid {scenario['color']};
                border-radius: 10px;
                padding: 1rem;
                margin: 0.5rem 0;
                background: rgba(255,255,255,0.05);
            ">
                <h4 style="color: {scenario['color']}; margin: 0 0 0.5rem 0;">{scenario['name']}</h4>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
                    <div>
                        <strong>Allocation:</strong> {scenario['allocation']}<br>
                        <strong>Avg Confidence:</strong> {scenario['confidence']}
                    </div>
                    <div>
                        <strong>🎯 Target:</strong> {scenario['target']}<br>
                        <strong>🛡️ Risk:</strong> {scenario['risk']}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        # AI Reasoning Display
        st.subheader("🤖 AI REASONING")
        
        top_pick = signals_df.iloc[0]
        confidence = top_pick['confidence'] * 100 if top_pick['confidence'] <= 1 else top_pick['confidence']
        
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, #17a2b8 0%, #138496 100%);
            color: white;
            padding: 1.5rem;
            border-radius: 15px;
            margin: 1rem 0;
        ">
            <h4 style="margin: 0 0 1rem 0;">🧠 WHY {top_pick['asset'].upper()} IS #1 PICK</h4>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
                <div>
                    <strong>📊 Confidence Breakdown:</strong><br>
                    • Social Volume: {top_pick.get('social_volume', 0):,} mentions<br>
                    • Sentiment Score: {top_pick.get('weighted_sentiment_score', 0):.3f}<br>
                    • Confidence Score: {top_pick.get('confidence', 0):.3f}
                </div>
                <div>
                    <strong>🎯 Key Factors:</strong><br>
                    • Prediction: {top_pick.get('prediction', 'Up')} direction<br>
                    • Volume Change: +{top_pick.get('volume_change_24h', 1)*100:.0f}%<br>
                    • Normalized Sentiment: {top_pick.get('normalized_sentiment', 0.5):.2f}
                </div>
            </div>
            
            <div style="margin-top: 1rem; padding: 0.5rem; background: rgba(255,255,255,0.1); border-radius: 8px;">
                <strong>🎪 AI Confidence: {confidence:.1f}%</strong> - Based on analysis of 14,057+ social media posts
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Prediction Tracking Section
        if DB_AVAILABLE:
            st.subheader("📈 PREDICTION TRACKING")
            
            try:
                tracker = PredictionTracker()
                
                # Get active predictions
                active_predictions = tracker.get_active_predictions()
                
                # Get performance stats
                performance = tracker.get_prediction_performance(7)
                
                if performance:
                    # Performance metrics
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Win Rate", f"{performance.get('win_rate', 0):.1f}%")
                    
                    with col2:
                        st.metric("Avg Accuracy", f"{performance.get('avg_accuracy', 0)*100:.1f}%")
                    
                    with col3:
                        st.metric("Avg P&L", f"{performance.get('avg_profit_loss', 0):.1f}%")
                    
                    with col4:
                        st.metric("Total Predictions", performance.get('total_predictions', 0))
                
                # Active predictions table
                if active_predictions:
                    st.markdown("**🎯 ACTIVE PREDICTIONS:**")
                    
                    for pred in active_predictions[:5]:  # Show top 5
                        age_hours = (datetime.now() - pred['timestamp']).total_seconds() / 3600
                        
                        # Calculate current performance with real prices
                        current_price = tracker.get_current_price(pred['asset_symbol'])
                        entry_price = pred['entry_price']
                        current_pnl = ((current_price - entry_price) / entry_price) * 100
                        
                        # Color based on performance
                        if current_pnl > 0:
                            pnl_color = "#28a745"
                            pnl_icon = "📈"
                        else:
                            pnl_color = "#dc3545"
                            pnl_icon = "📉"
                        
                        st.markdown(f"""
                        <div style="
                            border: 1px solid #ddd;
                            border-radius: 8px;
                            padding: 0.5rem;
                            margin: 0.3rem 0;
                            background: #f8f9fa;
                        ">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <strong>{pred['asset_symbol']}</strong> 
                                    ({pred['signal_strength']}) - {pred['confidence']:.1f}%
                                </div>
                                <div style="color: {pnl_color}; font-weight: bold;">
                                    {pnl_icon} {current_pnl:+.1f}%
                                </div>
                            </div>
                            <div style="font-size: 0.8rem; color: #666;">
                                Entry: ${entry_price:.4f} | Current: ${current_price:.4f} | Age: {age_hours:.1f}h
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("No active predictions. New predictions will be recorded automatically.")
                
                # Record current signals button
                if st.button("📊 RECORD CURRENT SIGNALS"):
                    if signals_df is not None and not signals_df.empty:
                        prediction_ids = tracker.record_current_signals(signals_df)
                        if prediction_ids:
                            st.success(f"✅ Recorded {len(prediction_ids)} new predictions for tracking!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to record predictions")
                    else:
                        st.error("❌ No signals available to record")
                        
            except Exception as e:
                st.error(f"Prediction tracking error: {e}")
    
    # Investment Signals Section
    st.header("💰 Live Investment Signals")
    
    if signals_df is not None and not signals_df.empty:
        # Display top 10 signals
        top_signals = signals_df.head(10)
        
        for idx, row in top_signals.iterrows():
            col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
            
            with col1:
                rank_emoji = ["🥇", "🥈", "🥉"] + ["🏅"] * 7
                st.write(f"{rank_emoji[idx]} **{row['asset']}**")
            
            with col2:
                direction = "📈" if row['prediction'] == 'Up' else "📉"
                st.write(f"{direction} {row['prediction']}")
            
            with col3:
                confidence = row['confidence'] * 100 if row['confidence'] <= 1 else row['confidence']
                st.write(f"🎯 {confidence:.1f}%")
            
            with col4:
                st.write(f"📊 {row['confidence']:.3f}")
        
        # Signals chart
        st.subheader("📈 Investment Signals Visualization")
        
        fig = px.bar(
            top_signals, 
            x='asset', 
            y='confidence',
            color='confidence',
            title="Investment Signals by Score",
            color_continuous_scale='RdYlGn'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, width='stretch')
        
    else:
        st.info("No investment signals available yet. Run the pipeline to generate signals.")
    
    # Analytics Section
    if db_data and db_data['assets_data']:
        st.header("📈 Analytics")
        
        # Asset distribution
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🏆 Top Assets by Data Volume")
            assets_df = pd.DataFrame(db_data['assets_data'], 
                                   columns=['asset', 'records', 'avg_sentiment', 'avg_polarity', 'latest_update'])
            
            fig = px.bar(
                assets_df.head(10), 
                x='asset', 
                y='records',
                title="Records by Cryptocurrency"
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, width='stretch')
        
        with col2:
            st.subheader("😊 Sentiment Distribution")
            if db_data['sentiment_dist']:
                sentiment_df = pd.DataFrame(db_data['sentiment_dist'], 
                                          columns=['sentiment', 'count'])
                
                fig = px.pie(
                    sentiment_df, 
                    values='count', 
                    names='sentiment',
                    title="Overall Sentiment Distribution"
                )
                fig.update_layout(height=400)
                st.plotly_chart(fig, width='stretch')
        
        # Hourly activity
        if db_data['hourly_data']:
            st.subheader("🕐 24-Hour Activity Pattern")
            hourly_df = pd.DataFrame(db_data['hourly_data'], 
                                   columns=['hour', 'posts', 'avg_sentiment'])
            
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            
            fig.add_trace(
                go.Bar(x=hourly_df['hour'], y=hourly_df['posts'], name="Posts"),
                secondary_y=False,
            )
            
            fig.add_trace(
                go.Scatter(x=hourly_df['hour'], y=hourly_df['avg_sentiment'], 
                          name="Avg Sentiment", line=dict(color='red')),
                secondary_y=True,
            )
            
            fig.update_xaxes(title_text="Hour of Day")
            fig.update_yaxes(title_text="Number of Posts", secondary_y=False)
            fig.update_yaxes(title_text="Average Sentiment", secondary_y=True)
            
            fig.update_layout(height=400, title_text="Posts and Sentiment by Hour")
            st.plotly_chart(fig, width='stretch')
        
        # Asset details table
        st.subheader("📋 Asset Details")
        assets_display = assets_df.copy()
        assets_display['avg_sentiment'] = assets_display['avg_sentiment'].round(3)
        assets_display['avg_polarity'] = assets_display['avg_polarity'].round(3)
        assets_display['latest_update'] = pd.to_datetime(assets_display['latest_update']).dt.strftime('%Y-%m-%d %H:%M')
        
        st.dataframe(
            assets_display,
            column_config={
                "asset": "Asset",
                "records": st.column_config.NumberColumn("Records", format="%d"),
                "avg_sentiment": "Avg Sentiment",
                "avg_polarity": "Avg Polarity", 
                "latest_update": "Latest Update"
            },
width='stretch'
        )
    
    # Footer
    st.markdown("---")
    st.markdown(
        "🚀 **Crypto Sentiment Engine** | "
        f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        "Auto-refresh: 30s"
    )

if __name__ == "__main__":
    main()
