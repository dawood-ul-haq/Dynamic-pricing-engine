"""
Main Flask Web Application Entrypoint for Dynamic Pricing Engine.
Loads trained ML models on startup and serves the dashboard and REST APIs.
"""

import os
from flask import Flask, render_template
from routes.api import api_bp
from services.demand_predictor import demand_predictor

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

# Register API routes
app.register_blueprint(api_bp)


@app.route("/")
def index():
    """Serves the main real-time dynamic pricing dashboard."""
    return render_template("dashboard.html")


def init_app():
    """Ensure datasets and trained models exist before launching."""
    print("=" * 60)
    print("  AI-POWERED DYNAMIC PRICING ENGINE - HACKATHON SERVER")
    print("=" * 60)
    
    # Load ML Demand Model
    loaded = demand_predictor.load_model()
    if not loaded:
        print("[Startup] Model not found on disk. Initiating training...")
        from data.generate_datasets import generate_all
        generate_all()
        demand_predictor.train_and_save("combined_demand_training.csv", model_type="hist_gb")
    
    print("[Startup] System initialized and ready for real-time inference.")
    print("=" * 60)


init_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
