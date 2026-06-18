import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, inspect
import plotly.express as px

# 1. Page Configuration
st.set_page_config(page_title="Weather Analytics Dashboard", layout="wide")
st.title("Global Weather Analytics & Extreme Events")

# 2. Database Connection Function (Cached so it doesn't reload every click)
@st.cache_data
def load_data():
    engine = create_engine("sqlite:///weather_pipeline.db")
    
    # Check if table exists
    inspector = inspect(engine)
    if 'weather_observations' in inspector.get_table_names():
        obs_query = "SELECT location_name, timestamp, temperature_c, precipitation_mm, wind_speed_kmh, humidity FROM weather_observations"
    else:
        # Table doesn't exist, return empty dataframe
        return pd.DataFrame(columns=['location_name', 'timestamp', 'temperature_c', 'precipitation_mm', 'wind_speed_kmh', 'humidity']), pd.DataFrame()
        
    df_obs = pd.read_sql(obs_query, engine)
    df_obs['timestamp'] = pd.to_datetime(df_obs['timestamp'])
    
    events_query = "SELECT event_type, start_date, severity_z_score FROM extreme_events"
    try:
        df_events = pd.read_sql(events_query, engine)
        df_events['start_date'] = pd.to_datetime(df_events['start_date'])
    except Exception:
        df_events = pd.DataFrame(columns=['event_type', 'start_date', 'severity_z_score'])
        
    return df_obs, df_events

# Load the data into the app
df_obs, df_events = load_data()

# 3. Sidebar UI for refresh
st.sidebar.header("Control Panel")
if st.sidebar.button("Refresh Data"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.info(
    "Use this dashboard to analyze real-time climate telemetry, "
    "query metrics at precise hours, and compare different cities' records."
)

if df_obs.empty:
    st.warning("No weather observations found in the database. Please run 'python main.py' to ingest some weather data first.")
else:
    # Get unique locations from the database
    city_list = df_obs['location_name'].unique().tolist()
    
    # 4. Multi-tab Navigation
    tab1, tab2, tab3 = st.tabs([
        "Single City Analytics", 
        "Multi-City Comparison", 
        "Time-Specific Weather Query"
    ])
    
    # Tab 1: Single City Analytics
    with tab1:
        st.subheader("Single City Telemetry & Trends")
        col_select, col_empty = st.columns([1, 2])
        with col_select:
            selected_city = st.selectbox("Choose a City to Analyze", city_list, key="single_city_select")
            
        filtered_df = df_obs.loc[df_obs['location_name'] == selected_city].sort_values(by='timestamp')
        
        if not filtered_df.empty:
            # Metrics Section
            latest_reading = filtered_df.iloc[-1]
            
            col_m1, col_m2, col_m3, col_m4 = st.columns(4)
            col_m1.metric("Latest Temperature", f"{latest_reading['temperature_c']:.1f} °C")
            col_m2.metric("Latest Precipitation", f"{latest_reading['precipitation_mm']:.1f} mm")
            col_m3.metric("Latest Wind Speed", f"{latest_reading['wind_speed_kmh']:.1f} km/h")
            
            humidity_val = f"{latest_reading['humidity']:.1f} %" if 'humidity' in latest_reading and pd.notnull(latest_reading['humidity']) else "N/A"
            col_m4.metric("Latest Humidity", humidity_val)
            
            st.divider()
            
            # Interactive Chart for selected metric
            metric_choice = st.selectbox(
                "Select Metric for Timeline Visual", 
                ["Temperature (°C)", "Precipitation (mm)", "Wind Speed (km/h)", "Humidity (%)"],
                key="metric_visual"
            )
            
            metric_choice_str = metric_choice if metric_choice is not None else "Temperature (°C)"
            y_col = {
                "Temperature (°C)": "temperature_c",
                "Precipitation (mm)": "precipitation_mm",
                "Wind Speed (km/h)": "wind_speed_kmh",
                "Humidity (%)": "humidity"
            }[metric_choice_str]
            
            fig = px.line(
                filtered_df, 
                x="timestamp", 
                y=y_col, 
                title=f"Hourly {metric_choice_str} Trend: {selected_city}",
                markers=True,
                color_discrete_sequence=["#3b82f6"]
            )
            fig.update_layout(hovermode="x unified", template="plotly_dark")
            st.plotly_chart(fig, use_container_width=True)
            
            # Plot 3: Precipitation Frequency Histogram
            st.markdown("#### Precipitation Frequency (Intensity Distribution)")
            fig_hist = px.histogram(
                filtered_df,
                x="precipitation_mm",
                nbins=20,
                title=f"Precipitation Intensity Frequency: {selected_city}",
                labels={"precipitation_mm": "Precipitation (mm)"},
                template="plotly_dark",
                color_discrete_sequence=["#10b981"]
            )
            fig_hist.update_layout(hovermode="x unified")
            st.plotly_chart(fig_hist, use_container_width=True)
        else:
            st.info("No records found for the selected city.")

    # Tab 2: Multi-City Comparison
    with tab2:
        st.subheader("Multi-City Comparative Analytics")
        
        selected_cities = st.multiselect(
            "Choose Cities to Compare", 
            city_list, 
            default=city_list[:2] if len(city_list) >= 2 else city_list,
            key="compare_cities_select"
        )
        
        if len(selected_cities) > 0:
            compare_df = df_obs.loc[df_obs['location_name'].isin(selected_cities)].sort_values(by='timestamp')
            
            # Comparative plots
            compare_metric = st.selectbox(
                "Metric to Compare", 
                ["Temperature (°C)", "Precipitation (mm)", "Wind Speed (km/h)", "Humidity (%)"],
                key="compare_metric_select"
            )
            
            compare_metric_str = compare_metric if compare_metric is not None else "Temperature (°C)"
            comp_y_col = {
                "Temperature (°C)": "temperature_c",
                "Precipitation (mm)": "precipitation_mm",
                "Wind Speed (km/h)": "wind_speed_kmh",
                "Humidity (%)": "humidity"
            }[compare_metric_str]
            
            fig_comp = px.line(
                compare_df, 
                x="timestamp", 
                y=comp_y_col, 
                color="location_name",
                title=f"Multi-City Comparison: {compare_metric_str}",
                markers=True
            )
            fig_comp.update_layout(hovermode="x unified", template="plotly_dark")
            st.plotly_chart(fig_comp, use_container_width=True)
            
            # Summary Table
            st.markdown("### Aggregated Summary Stats Comparison")
            summary_data = []
            for city in selected_cities:
                city_df = compare_df[compare_df['location_name'] == city]
                summary_data.append({
                    "City": city,
                    "Avg Temp (°C)": round(city_df['temperature_c'].mean(), 2) if 'temperature_c' in city_df else None,
                    "Max Temp (°C)": round(city_df['temperature_c'].max(), 2) if 'temperature_c' in city_df else None,
                    "Avg Humidity (%)": round(city_df['humidity'].mean(), 2) if 'humidity' in city_df and pd.notnull(city_df['humidity'].mean()) else None,
                    "Max Wind Speed (km/h)": round(city_df['wind_speed_kmh'].max(), 2) if 'wind_speed_kmh' in city_df else None,
                    "Total Rain (mm)": round(city_df['precipitation_mm'].sum(), 2) if 'precipitation_mm' in city_df else None,
                })
            st.dataframe(pd.DataFrame(summary_data), use_container_width=True)
            
            # Correlation Analysis Sub-section
            st.markdown("### Correlation Analysis")
            
            # 1. Cross-City Correlation Heatmap
            st.markdown("#### Cross-City Metric Correlation Matrix")
            if len(selected_cities) >= 2:
                try:
                    # Pivot table to align timestamps across selected cities
                    pivot_df = compare_df.pivot_table(index='timestamp', columns='location_name', values=comp_y_col, aggfunc='mean')
                    pivot_df = pivot_df.ffill().bfill()
                    
                    # Calculate Pearson correlation matrix
                    city_corr = pivot_df.corr()
                    
                    # Render premium Plotly heatmap
                    fig_heatmap = px.imshow(
                        city_corr,
                        text_auto=".2f",
                        aspect="auto",
                        color_continuous_scale="RdBu_r",
                        range_color=[-1, 1],
                        labels=dict(color="Correlation"),
                        title=f"Cross-City Pearson Correlation: {compare_metric_str}",
                        template="plotly_dark"
                    )
                    st.plotly_chart(fig_heatmap, use_container_width=True)
                except Exception as e:
                    st.warning(f"Could not calculate cross-city correlation matrix: {e}")
            else:
                st.info("Select at least 2 cities to display the cross-city correlation heatmap.")
                
            # 2. Wind Profile Analysis (Diurnal Polar Plot)
            st.markdown("#### Diurnal Wind Speed Profile (Clock Polar Plot)")
            try:
                # Add hour of day column safely and pivot/group to get mean wind speed per hour
                diurnal_df = compare_df.copy()
                diurnal_df['hour'] = diurnal_df['timestamp'].dt.hour
                diurnal_wind = diurnal_df.groupby(['hour', 'location_name'])['wind_speed_kmh'].mean().reset_index()
                
                fig_polar = px.line_polar(
                    diurnal_wind,
                    r="wind_speed_kmh",
                    theta="hour",
                    color="location_name",
                    line_close=True,
                    title="Average Hourly Wind Speed Profile (24-Hour Clock)",
                    template="plotly_dark"
                )
                st.plotly_chart(fig_polar, use_container_width=True)
            except Exception as e:
                st.warning(f"Could not render polar chart: {e}")
                
            st.markdown("#### Cross-Metric In-City Correlation Plots (with Trend Lines)")
            col_sc1, col_sc2 = st.columns(2)
            with col_sc1:
                fig_scatter = px.scatter(
                    compare_df,
                    x="temperature_c",
                    y="humidity",
                    color="location_name",
                    trendline="ols",
                    title="Correlation: Temperature vs Humidity (OLS Trend)",
                    labels={"temperature_c": "Temperature (°C)", "humidity": "Humidity (%)"},
                    template="plotly_dark"
                )
                st.plotly_chart(fig_scatter, use_container_width=True)
            with col_sc2:
                fig_scatter2 = px.scatter(
                    compare_df,
                    x="temperature_c",
                    y="wind_speed_kmh",
                    color="location_name",
                    trendline="ols",
                    title="Correlation: Temperature vs Wind Speed (OLS Trend)",
                    labels={"temperature_c": "Temperature (°C)", "wind_speed_kmh": "Wind Speed (km/h)"},
                    template="plotly_dark"
                )
                st.plotly_chart(fig_scatter2, use_container_width=True)
        else:
            st.info("Please select at least one city to perform comparisons.")

    # Tab 3: Time-Specific Weather Query
    with tab3:
        st.subheader("Precise Time Weather Query")
        
        q_col1, q_col2 = st.columns(2)
        
        with q_col1:
            query_city = st.selectbox("Select City for Query", city_list, key="query_city_select")
            city_obs = df_obs.loc[df_obs['location_name'] == query_city].sort_values(by='timestamp')
            
            if not city_obs.empty:
                # Get available dates
                available_dates = city_obs['timestamp'].dt.date.unique().tolist()
                selected_date = st.date_input(
                    "Select Date", 
                    value=available_dates[-1] if available_dates else None,
                    min_value=min(available_dates) if available_dates else None,
                    max_value=max(available_dates) if available_dates else None,
                    key="query_date_input"
                )
                
                if selected_date is not None:
                    # Filter for date
                    date_obs = city_obs[city_obs['timestamp'].dt.date == selected_date]
                    
                    if not date_obs.empty:
                        # Select available hours
                        available_hours = date_obs['timestamp'].dt.time.unique().tolist()
                        selected_time = st.selectbox("Select Specific Hour", available_hours, key="query_time_select")
                        
                        # Exact Timestamp Matching
                        target_ts = pd.Timestamp.combine(selected_date, selected_time)
                        exact_obs = date_obs[date_obs['timestamp'] == target_ts]
                        
                        if not exact_obs.empty:
                            obs_row = exact_obs.iloc[0]
                            
                            st.markdown(f"#### Weather Report for **{query_city}**")
                            st.markdown(f"**Timestamp:** `{target_ts.strftime('%Y-%m-%d %H:%M')}`")
                            
                            # Big stats cards
                            sc1, sc2, sc3, sc4 = st.columns(4)
                            sc1.metric("Temperature", f"{obs_row['temperature_c']:.1f} °C")
                            sc2.metric("Precipitation", f"{obs_row['precipitation_mm']:.1f} mm")
                            sc3.metric("Wind Speed", f"{obs_row['wind_speed_kmh']:.1f} km/h")
                            
                            exact_hum = f"{obs_row['humidity']:.1f} %" if 'humidity' in obs_row and pd.notnull(obs_row['humidity']) else "N/A"
                            sc4.metric("Humidity", exact_hum)
                        else:
                            st.error("No observation recorded at the exact hour selected.")
                    else:
                        st.error("No telemetry logs found for the selected date.")
            else:
                st.info("No logs available for the selected city.")
                
        with q_col2:
            st.markdown("#### Weather Query References")
            st.info(
                "Telemetry coordinates and weather logs are cached in the local database. "
                "The form on the left queries specific hours to give temperature, windspeed, and humidity details."
            )
            if not city_obs.empty:
                st.markdown(f"##### Recent Ingested Logs for {query_city}:")
                log_cols = ['timestamp', 'temperature_c', 'humidity', 'wind_speed_kmh', 'precipitation_mm']
                st.dataframe(
                    city_obs.tail(10)[log_cols],
                    use_container_width=True
                )

# 5. Global Extreme Events Log
st.divider()
st.subheader("Global Extreme Weather Events Log")
if df_events.empty:
    st.success("No extreme events detected in the database. All metrics are normal.")
else:
    df_events_sorted = df_events.sort_values('severity_z_score', ascending=False)
    st.dataframe(df_events_sorted, use_container_width=True)