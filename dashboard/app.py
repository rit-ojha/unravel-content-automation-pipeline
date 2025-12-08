"""
Travel Discovery Content Dashboard
Built with Plotly Dash for visual analytics of travel content inventory
"""

import dash
from dash import dcc, html
import plotly.graph_objs as go
import plotly.express as px
from data_retrieval import DashboardDataRetriever
import pandas as pd
from datetime import datetime

# ==================== COLOR PALETTE ====================
COLORS = {
    'primary': '#1F3A5F',      # Navy
    'accent': '#4BA3C3',       # Sky Blue
    'highlight': '#6ED3CF',    # Aqua
    'success': '#4CAF50',      # Green
    'warning': '#F4A261',      # Orange
    'error': '#E76F51',        # Red
    'background': '#0F1C2E',   # Dark Navy Blue
    'background_secondary': '#1A2942',  # Medium Dark Blue
    'white': '#FFFFFF',
    'card_bg': '#243447',      # Card background
    'border': '#2D4057',       # Darker border
    'text_secondary': '#94A3B8',  # Light gray-blue text
    'text_light': '#E2E8F0'    # Very light text
}

# Chart color sequence for multi-series
CHART_COLORS = [
    COLORS['accent'],
    COLORS['highlight'],
    COLORS['success'],
    COLORS['warning'],
    COLORS['error']
]

# ==================== INITIALIZE APP ====================
app = dash.Dash(
    __name__,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}]
)
app.title = "Travel Discovery Content Dashboard"

# Initialize data retriever
data_retriever = DashboardDataRetriever()

# ==================== HELPER FUNCTIONS ====================

def create_stat_card(title, value, subtitle="", icon=None, trend=None):
    """Create a stat card component"""
    
    trend_indicator = ""
    if trend:
        if trend > 0:
            trend_indicator = html.Div(
                [html.Span("▲", style={'marginRight': '4px'}), f"+{trend}%"],
                style={
                    'color': COLORS['success'],
                    'fontSize': '14px',
                    'fontWeight': '600',
                    'marginTop': '8px'
                }
            )
        elif trend < 0:
            trend_indicator = html.Div(
                [html.Span("▼", style={'marginRight': '4px'}), f"{trend}%"],
                style={
                    'color': COLORS['error'],
                    'fontSize': '14px',
                    'fontWeight': '600',
                    'marginTop': '8px'
                }
            )
    
    return html.Div([
        html.Div([
            html.Div(title, style={
                'color': COLORS['accent'],
                'fontSize': '14px',
                'fontWeight': '600',
                'marginBottom': '12px',
                'textTransform': 'uppercase',
                'letterSpacing': '0.5px'
            }),
            html.Div(str(value), style={
                'color': COLORS['text_light'],
                'fontSize': '36px',
                'fontWeight': '700',
                'marginBottom': '4px'
            }),
            html.Div(subtitle, style={
                'color': COLORS['text_secondary'],
                'fontSize': '13px',
                'marginTop': '4px'
            }),
            trend_indicator
        ], style={'padding': '24px'})
    ], style={
        'backgroundColor': COLORS['card_bg'],
        'borderRadius': '16px',
        'border': f"1px solid {COLORS['border']}",
        'borderTop': f"4px solid {COLORS['accent']}",
        'boxShadow': '0 4px 12px rgba(0,0,0,0.3)',
        'transition': 'transform 0.2s, box-shadow 0.2s',
        'height': '100%',
        'minHeight': '160px'
    }, className='stat-card')


def create_chart_container(title, chart_component, subtitle=""):
    """Create a container for charts with consistent styling"""
    return html.Div([
        html.Div([
            html.H3(title, style={
                'color': COLORS['text_light'],
                'fontSize': '20px',
                'fontWeight': '700',
                'marginBottom': '4px'
            }),
            html.P(subtitle, style={
                'color': COLORS['text_secondary'],
                'fontSize': '14px',
                'marginBottom': '20px'
            }) if subtitle else None,
            chart_component
        ], style={'padding': '24px'})
    ], style={
        'backgroundColor': COLORS['card_bg'],
        'borderRadius': '16px',
        'border': f"1px solid {COLORS['border']}",
        'boxShadow': '0 4px 12px rgba(0,0,0,0.3)',
        'marginBottom': '24px'
    })


# ==================== DATA PREPARATION ====================

# Get all statistics
total_files = data_retriever.get_total_files()
total_countries = data_retriever.get_total_countries()
total_cities = data_retriever.get_total_cities()
total_items = data_retriever.get_total_items()
total_storage = data_retriever.get_total_storage_mb()
video_count = data_retriever.get_video_count()
image_count = data_retriever.get_image_count()
total_video_hours = data_retriever.get_total_video_duration_hours()

# Geographic data
geo_distribution = data_retriever.get_geographic_distribution()
country_summary = data_retriever.get_country_summary()
city_summary = data_retriever.get_city_summary()

# Resolution data
resolution_summary = data_retriever.get_resolution_summary()

# Duration data
duration_distribution = data_retriever.get_duration_distribution()
duration_stats = data_retriever.get_video_duration_stats()

# Daily loads
daily_loads = data_retriever.get_daily_loads()

# Media type distribution
media_type_dist = data_retriever.get_media_type_distribution()

# ==================== BUILD COMPONENTS ====================

# 1. STAT CARDS
stat_cards_row = html.Div([
    html.Div([
        create_stat_card(
            "Total Content",
            f"{total_files:,}",
            "Media files available"
        )
    ], style={'flex': '1', 'minWidth': '200px', 'padding': '8px'}),
    
    html.Div([
        create_stat_card(
            "Countries",
            f"{total_countries}",
            "Global destinations"
        )
    ], style={'flex': '1', 'minWidth': '200px', 'padding': '8px'}),
    
    html.Div([
        create_stat_card(
            "Cities",
            f"{total_cities}",
            "Urban locations"
        )
    ], style={'flex': '1', 'minWidth': '200px', 'padding': '8px'}),
    
    html.Div([
        create_stat_card(
            "Venues",
            f"{total_items}",
            "Hotels & attractions"
        )
    ], style={'flex': '1', 'minWidth': '200px', 'padding': '8px'}),
    
    html.Div([
        create_stat_card(
            "Video Content",
            f"{total_video_hours}h",
            f"{video_count:,} videos total"
        )
    ], style={'flex': '1', 'minWidth': '200px', 'padding': '8px'}),
], style={
    'display': 'flex',
    'flexWrap': 'wrap',
    'margin': '0 -8px',
    'marginBottom': '24px'
})


# 2. GEOGRAPHICAL COVERAGE MAP
# Create a world map with country and city data
if not city_summary.empty:
    # Aggregate by country for choropleth background
    country_data = city_summary.groupby('country').agg({
        'total_files': 'sum',
        'items': 'sum'
    }).reset_index()
    
    # Find country with most content for default zoom
    top_country = country_data.loc[country_data['total_files'].idxmax(), 'country']
    
    # Country zoom coordinates (define FIRST before using in fallback)
    country_coordinates = {
        'India': {'lat': 20.5937, 'lon': 78.9629, 'scale': 3.5},
        'United States': {'lat': 37.0902, 'lon': -95.7129, 'scale': 2.5},
        'USA': {'lat': 37.0902, 'lon': -95.7129, 'scale': 2.5},
        'China': {'lat': 35.8617, 'lon': 104.1954, 'scale': 2.8},
        'Brazil': {'lat': -14.2350, 'lon': -51.9253, 'scale': 2.8},
        'United Kingdom': {'lat': 55.3781, 'lon': -3.4360, 'scale': 5.0},
        'UK': {'lat': 55.3781, 'lon': -3.4360, 'scale': 5.0},
        'France': {'lat': 46.2276, 'lon': 2.2137, 'scale': 4.5},
        'Germany': {'lat': 51.1657, 'lon': 10.4515, 'scale': 4.5},
        'Italy': {'lat': 41.8719, 'lon': 12.5674, 'scale': 4.5},
        'Spain': {'lat': 40.4637, 'lon': -3.7492, 'scale': 4.0},
        'Japan': {'lat': 36.2048, 'lon': 138.2529, 'scale': 4.0},
        'Australia': {'lat': -25.2744, 'lon': 133.7751, 'scale': 2.5},
        'Canada': {'lat': 56.1304, 'lon': -106.3468, 'scale': 2.0},
        'Mexico': {'lat': 23.6345, 'lon': -102.5528, 'scale': 3.5},
        'Thailand': {'lat': 15.8700, 'lon': 100.9925, 'scale': 4.5},
        'Indonesia': {'lat': -0.7893, 'lon': 113.9213, 'scale': 3.0},
        'Turkey': {'lat': 38.9637, 'lon': 35.2433, 'scale': 4.0},
        'UAE': {'lat': 23.4241, 'lon': 53.8478, 'scale': 5.0},
        'South Africa': {'lat': -30.5595, 'lon': 22.9375, 'scale': 3.5},
        'Maldives': {'lat': 3.2028, 'lon': 73.2207, 'scale': 6.0},
    }
    
    # Get coordinates for top country, default to world view
    center_coords = country_coordinates.get(top_country, {'lat': 20, 'lon': 0, 'scale': 1.0})
    
    # City coordinates for markers (approximations for major cities)
    city_coordinates = {
        'Male': {'lat': 4.1755, 'lon': 73.5093},
        'Mumbai': {'lat': 19.0760, 'lon': 72.8777},
        'Delhi': {'lat': 28.7041, 'lon': 77.1025},
        'Bangalore': {'lat': 12.9716, 'lon': 77.5946},
        'Tokyo': {'lat': 35.6762, 'lon': 139.6503},
        'Osaka': {'lat': 34.6937, 'lon': 135.5023},
        'Kyoto': {'lat': 35.0116, 'lon': 135.7681},
        'New York': {'lat': 40.7128, 'lon': -74.0060},
        'Los Angeles': {'lat': 34.0522, 'lon': -118.2437},
        'London': {'lat': 51.5074, 'lon': -0.1278},
        'Paris': {'lat': 48.8566, 'lon': 2.3522},
        'Dubai': {'lat': 25.2048, 'lon': 55.2708},
        'Singapore': {'lat': 1.3521, 'lon': 103.8198},
        'Bangkok': {'lat': 13.7563, 'lon': 100.5018},
        'Sydney': {'lat': -33.8688, 'lon': 151.2093},
        'Melbourne': {'lat': -37.8136, 'lon': 144.9631},
        'Shanghai': {'lat': 31.2304, 'lon': 121.4737},
        'Beijing': {'lat': 39.9042, 'lon': 116.4074},
        'Hong Kong': {'lat': 22.3193, 'lon': 114.1694},
        'Seoul': {'lat': 37.5665, 'lon': 126.9780},
        'Toronto': {'lat': 43.6532, 'lon': -79.3832},
        'Vancouver': {'lat': 49.2827, 'lon': -123.1207},
        'Mexico City': {'lat': 19.4326, 'lon': -99.1332},
        'Rio de Janeiro': {'lat': -22.9068, 'lon': -43.1729},
        'Sao Paulo': {'lat': -23.5505, 'lon': -46.6333},
    }
    
    # Prepare city data for scatter markers
    city_summary_with_coords = city_summary.copy()
    city_summary_with_coords['lat'] = city_summary_with_coords['city'].map(
        lambda x: city_coordinates.get(x, {}).get('lat')
    )
    city_summary_with_coords['lon'] = city_summary_with_coords['city'].map(
        lambda x: city_coordinates.get(x, {}).get('lon')
    )
    
    # For cities without coordinates, use country center as fallback
    missing_coords = city_summary_with_coords['lat'].isna()
    if missing_coords.any():
        city_summary_with_coords.loc[missing_coords, 'lat'] = city_summary_with_coords.loc[missing_coords, 'country'].map(
            lambda x: country_coordinates.get(x, {}).get('lat')
        )
        city_summary_with_coords.loc[missing_coords, 'lon'] = city_summary_with_coords.loc[missing_coords, 'country'].map(
            lambda x: country_coordinates.get(x, {}).get('lon')
        )
    
    city_summary_with_coords = city_summary_with_coords.dropna(subset=['lat', 'lon'])
    
    # Create map figure
    geo_fig = go.Figure()
    
    # Add choropleth for countries with stronger colors
    geo_fig.add_trace(go.Choropleth(
        locations=country_data['country'],
        z=country_data['total_files'],
        locationmode='country names',
        colorscale=[
            [0, '#B8D4E8'],      # Light blue for low values
            [0.5, COLORS['highlight']],  # Aqua for medium
            [0.75, COLORS['accent']],    # Sky blue for high
            [1, COLORS['primary']]       # Navy for highest
        ],
        text=country_data['country'],
        hovertemplate='<b>%{text}</b><br>Total Files: %{z}<br>Cities: %{customdata}<extra></extra>',
        customdata=country_data['items'],
        marker=dict(
            line=dict(color='#FFFFFF', width=1.5)
        ),
        colorbar=dict(
            title=dict(
                text="Files",
                font=dict(color=COLORS['text_light'], size=12)
            ),
            tickfont=dict(color=COLORS['text_secondary'], size=10),
            x=1.02,
            len=0.7,
            bgcolor=COLORS['card_bg'],
            bordercolor=COLORS['border'],
            borderwidth=1
        ),
        showscale=True,
        zmin=0,
        name='Countries'
    ))
    
    # Add city markers for better visibility of small countries
    if not city_summary_with_coords.empty:
        # Calculate marker sizes with minimum size for visibility
        max_files = city_summary_with_coords['total_files'].max()
        marker_sizes = (city_summary_with_coords['total_files'] / max_files * 15 + 10).tolist()
        
        geo_fig.add_trace(go.Scattergeo(
            lon=city_summary_with_coords['lon'],
            lat=city_summary_with_coords['lat'],
            text=city_summary_with_coords['city'],
            customdata=city_summary_with_coords[['country', 'total_files', 'items']],
            hovertemplate='<b>%{text}</b><br>Country: %{customdata[0]}<br>Files: %{customdata[1]}<br>Venues: %{customdata[2]}<extra></extra>',
            mode='markers',
            marker=dict(
                size=marker_sizes,
                color=COLORS['accent'],
                line=dict(color=COLORS['white'], width=2),
                sizemode='diameter',
                opacity=0.9
            ),
            name='Cities'
        ))
    
    geo_fig.update_geos(
        showcountries=True,
        countrycolor='#3D5A7F',
        showcoastlines=True,
        coastlinecolor='#5A7FA8',
        projection_type='natural earth',
        bgcolor=COLORS['card_bg'],
        showland=True,
        landcolor='#2A3F5F',
        showocean=True,
        oceancolor='#1A2942',
        center=dict(lat=center_coords['lat'], lon=center_coords['lon']),
        projection_scale=center_coords['scale']
    )
    
    geo_fig.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor=COLORS['card_bg'],
        plot_bgcolor=COLORS['card_bg'],
        font=dict(family='Arial, sans-serif', color=COLORS['text_light']),
        height=550,
        hoverlabel=dict(
            bgcolor=COLORS['primary'],
            font_size=12,
            font_family="Arial, sans-serif",
            font_color=COLORS['white']
        ),
        showlegend=False
    )
    
    geo_chart = create_chart_container(
        "Global Content Distribution",
        dcc.Graph(figure=geo_fig, config={'displayModeBar': True, 'scrollZoom': True}),
        f"Content coverage across {len(country_data)} countries and {len(city_summary)} cities • Focused on {top_country}"
    )
else:
    geo_chart = create_chart_container(
        "Global Content Distribution",
        html.Div("No geographical data available", style={
            'padding': '40px 20px',
            'textAlign': 'center',
            'color': COLORS['text_secondary']
        }),
        ""
    )


# 3. RESOLUTION/QUALITY DISTRIBUTION BAR CHART
if not resolution_summary.empty and len(resolution_summary) > 0:
    resolution_fig = go.Figure()
    
    resolution_fig.add_trace(go.Bar(
        x=resolution_summary['quality_category'],
        y=resolution_summary['count'],
        marker=dict(
            color=COLORS['accent'],
            line=dict(color=COLORS['highlight'], width=1)
        ),
        text=resolution_summary['count'],
        textposition='outside',
        textfont=dict(color=COLORS['text_light'], size=14, family='Arial, sans-serif'),
        hovertemplate='<b>%{x}</b><br>Files: %{y}<br><extra></extra>'
    ))
    
    resolution_fig.update_layout(
        title='',
        xaxis_title='Quality Category',
        yaxis_title='Number of Files',
        paper_bgcolor=COLORS['card_bg'],
        plot_bgcolor=COLORS['card_bg'],
        font=dict(family='Arial, sans-serif', color=COLORS['text_light'], size=12),
        xaxis=dict(
            showgrid=False,
            showline=True,
            linecolor=COLORS['border'],
            tickfont=dict(color=COLORS['text_secondary'], size=11),
            title=dict(font=dict(color=COLORS['text_light']))
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='rgba(255,255,255,0.1)',
            showline=True,
            linecolor=COLORS['border'],
            tickfont=dict(color=COLORS['text_secondary'], size=11),
            title=dict(font=dict(color=COLORS['text_light']))
        ),
        margin=dict(l=60, r=40, t=20, b=80),
        height=400,
        hovermode='x unified'
    )
    
    resolution_chart = create_chart_container(
        "Content Quality Distribution",
        dcc.Graph(figure=resolution_fig, config={'displayModeBar': False}),
        "Video and image resolution breakdown"
    )
else:
    resolution_chart = create_chart_container(
        "Content Quality Distribution",
        html.Div([
            html.P(
                "Resolution data is not sufficiently available to accurately depict quality distribution.",
                style={
                    'color': COLORS['text_secondary'],
                    'fontSize': '14px',
                    'textAlign': 'center',
                    'padding': '40px 20px',
                    'backgroundColor': COLORS['background'],
                    'borderRadius': '8px'
                }
            )
        ]),
        "Requires width and height metadata"
    )


# 4. VIDEO DURATION ANALYSIS (DONUT CHART)
if not duration_distribution.empty:
    duration_fig = go.Figure()
    
    duration_fig.add_trace(go.Pie(
        labels=duration_distribution['duration_category'],
        values=duration_distribution['count'],
        hole=0.5,
        marker=dict(
            colors=CHART_COLORS,
            line=dict(color=COLORS['card_bg'], width=3)
        ),
        textposition='outside',
        textinfo='label+percent',
        textfont=dict(color=COLORS['text_light'], size=12, family='Arial, sans-serif'),
        hovertemplate='<b>%{label}</b><br>Videos: %{value}<br>Percentage: %{percent}<br><extra></extra>'
    ))
    
    # Add center annotation
    total_videos = duration_stats.get('total_videos', 0)
    avg_duration = duration_stats.get('avg_seconds', 0)
    
    duration_fig.add_annotation(
        text=f"<b>{total_videos}</b><br><span style='font-size:14px'>Videos</span>",
        x=0.5, y=0.5,
        font=dict(size=30, color=COLORS['text_light'], family='Arial, sans-serif'),
        showarrow=False
    )
    
    duration_fig.update_layout(
        title='',
        paper_bgcolor=COLORS['card_bg'],
        plot_bgcolor=COLORS['card_bg'],
        font=dict(family='Arial, sans-serif', color=COLORS['text_light']),
        margin=dict(l=20, r=20, t=20, b=20),
        height=450,
        showlegend=True,
        legend=dict(
            orientation='v',
            yanchor='middle',
            y=0.5,
            xanchor='left',
            x=1.05,
            font=dict(color=COLORS['text_light'], size=12)
        )
    )
    
    duration_chart = create_chart_container(
        "Video Duration Analysis",
        dcc.Graph(figure=duration_fig, config={'displayModeBar': False}),
        f"Average duration: {avg_duration}s | Total: {duration_stats.get('total_hours', 0)}h"
    )
else:
    duration_chart = create_chart_container(
        "Video Duration Analysis",
        html.Div("No video duration data available", style={
            'padding': '40px 20px',
            'textAlign': 'center',
            'color': COLORS['text_secondary'],
            'backgroundColor': COLORS['background'],
            'borderRadius': '8px'
        }),
        ""
    )


# 5. DAILY LOADS ANALYSIS (LINE CHART with area fill)
if not daily_loads.empty:
    daily_fig = go.Figure()
    
    # Add area chart for total files
    daily_fig.add_trace(go.Scatter(
        x=daily_loads['date'],
        y=daily_loads['file_count'],
        mode='lines+markers',
        name='Total Files',
        line=dict(color=COLORS['accent'], width=3),
        fill='tozeroy',
        fillcolor=f"rgba(75, 163, 195, 0.2)",
        marker=dict(
            size=8,
            color=COLORS['accent'],
            line=dict(color=COLORS['card_bg'], width=2)
        ),
        hovertemplate='<b>%{x}</b><br>Files: %{y}<br><extra></extra>'
    ))
    
    # Add line for videos
    daily_fig.add_trace(go.Scatter(
        x=daily_loads['date'],
        y=daily_loads['video_count'],
        mode='lines+markers',
        name='Videos',
        line=dict(color=COLORS['success'], width=2, dash='dot'),
        marker=dict(
            size=6,
            color=COLORS['success'],
            line=dict(color=COLORS['card_bg'], width=1)
        ),
        hovertemplate='<b>%{x}</b><br>Videos: %{y}<br><extra></extra>'
    ))
    
    # Add line for images
    daily_fig.add_trace(go.Scatter(
        x=daily_loads['date'],
        y=daily_loads['image_count'],
        mode='lines+markers',
        name='Images',
        line=dict(color=COLORS['warning'], width=2, dash='dot'),
        marker=dict(
            size=6,
            color=COLORS['warning'],
            line=dict(color=COLORS['card_bg'], width=1)
        ),
        hovertemplate='<b>%{x}</b><br>Images: %{y}<br><extra></extra>'
    ))
    
    daily_fig.update_layout(
        title='',
        xaxis_title='Date',
        yaxis_title='Number of Files',
        paper_bgcolor=COLORS['card_bg'],
        plot_bgcolor=COLORS['card_bg'],
        font=dict(family='Arial, sans-serif', color=COLORS['text_light'], size=12),
        xaxis=dict(
            showgrid=True,
            gridcolor='rgba(255,255,255,0.1)',
            showline=True,
            linecolor=COLORS['border'],
            tickfont=dict(color=COLORS['text_secondary'], size=11),
            title=dict(font=dict(color=COLORS['text_light'])),
            tickangle=-45
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='rgba(255,255,255,0.1)',
            showline=True,
            linecolor=COLORS['border'],
            tickfont=dict(color=COLORS['text_secondary'], size=11),
            title=dict(font=dict(color=COLORS['text_light']))
        ),
        margin=dict(l=60, r=40, t=20, b=100),
        height=400,
        hovermode='x unified',
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1,
            font=dict(color=COLORS['text_light'], size=11)
        )
    )
    
    daily_loads_chart = create_chart_container(
        "Daily Content Ingestion",
        dcc.Graph(figure=daily_fig, config={'displayModeBar': False}),
        "File uploads tracked by date"
    )
else:
    daily_loads_chart = create_chart_container(
        "Daily Content Ingestion",
        html.Div("No daily load data available", style={
            'padding': '40px 20px',
            'textAlign': 'center',
            'color': COLORS['text_secondary'],
            'backgroundColor': COLORS['background'],
            'borderRadius': '8px'
        }),
        ""
    )


# ==================== LAYOUT ====================

app.layout = html.Div([
    # Header
    html.Div([
        html.Div([
            html.H1("Travel Discovery Content Dashboard", style={
                'color': COLORS['text_light'],
                'fontSize': '32px',
                'fontWeight': '700',
                'marginBottom': '8px',
                'fontFamily': 'Arial, sans-serif'
            }),
            html.P([
                f"Last updated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
                html.Span(" | ", style={'margin': '0 8px'}),
                f"{total_files:,} total files across {total_countries} countries"
            ], style={
                'color': COLORS['accent'],
                'fontSize': '15px',
                'fontWeight': '600',
                'marginBottom': '0'
            })
        ], style={'padding': '32px 32px 24px 32px'})
    ], style={
        'backgroundColor': COLORS['background_secondary'],
        'borderBottom': f"1px solid {COLORS['border']}",
        'marginBottom': '24px'
    }),
    
    # Main Content
    html.Div([
        # Stat Cards
        stat_cards_row,
        
        # Daily Loads Analysis (Moved up - directly below stat cards)
        daily_loads_chart,
        
        # Video Duration Analysis & Quality Distribution (1x2 arrangement)
        html.Div([
            html.Div([
                duration_chart
            ], style={
                'flex': '1',
                'minWidth': '400px',
                'padding': '0 12px 0 0'
            }),
            html.Div([
                resolution_chart
            ], style={
                'flex': '1',
                'minWidth': '400px',
                'padding': '0 0 0 12px'
            })
        ], style={
            'display': 'flex',
            'flexWrap': 'wrap',
            'margin': '0 -12px'
        }),
        
        # Geographical Coverage (Moved to bottom)
        geo_chart,
        
        # Footer
        html.Div([
            html.P([
                "Travel Discovery Content Dashboard © 2025 | ",
                html.Span(f"Database: media_files_info.db", style={'fontWeight': '600', 'color': COLORS['accent']})
            ], style={
                'color': COLORS['text_secondary'],
                'fontSize': '13px',
                'textAlign': 'center',
                'margin': '0'
            })
        ], style={
            'padding': '24px',
            'borderTop': f"1px solid {COLORS['border']}",
            'marginTop': '32px',
            'backgroundColor': COLORS['background_secondary'],
            'borderRadius': '12px'
        })
        
    ], style={
        'padding': '0 32px 32px 32px',
        'maxWidth': '1600px',
        'margin': '0 auto'
    })
    
], style={
    'backgroundColor': COLORS['background'],
    'minHeight': '100vh',
    'fontFamily': 'Arial, sans-serif'
})


# ==================== CSS INJECTION ====================

app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            
            body {
                font-family: Arial, sans-serif;
                -webkit-font-smoothing: antialiased;
                -moz-osx-font-smoothing: grayscale;
            }
            
            .stat-card:hover {
                transform: scale(1.01);
                box-shadow: 0 6px 20px rgba(75, 163, 195, 0.35) !important;
                border-color: #4BA3C3 !important;
            }
            
            /* Smooth scrolling */
            html {
                scroll-behavior: smooth;
            }
            
            /* Custom scrollbar */
            ::-webkit-scrollbar {
                width: 12px;
                height: 12px;
            }
            
            ::-webkit-scrollbar-track {
                background: #1A2942;
                border-radius: 6px;
            }
            
            ::-webkit-scrollbar-thumb {
                background: #4BA3C3;
                border-radius: 6px;
                border: 2px solid #1A2942;
            }
            
            ::-webkit-scrollbar-thumb:hover {
                background: #6ED3CF;
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''


# ==================== RUN SERVER ====================

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8050)

