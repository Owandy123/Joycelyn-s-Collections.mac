from app import app, init_db

# Create starter tables for a preview deployment.
# Note: Vercel serverless filesystems are not persistent; use a hosted database
# before accepting real customer orders.
init_db()
