# Joycelyn's Collections — Python Flask website

## Run locally
1. Install Python 3.10+.
2. Extract the ZIP and open a terminal in the folder.
3. Run `pip install -r requirements.txt`
4. Run `python app.py`
5. Open http://127.0.0.1:5000

Default local admin: `admin` / `ChangeMe123!`. Change both credentials and set a strong `SECRET_KEY` before publishing.

## Included
- Homepage closely styled after the supplied screenshot: purple delivery strip, large Joycelyn's logo, search, cart, track order, pink navigation, hero banner, category tiles, girls' and boys' product rows and service strip.
- Matching pink/purple customer login and registration screen with child-fashion hero art and guest shopping.
- 50 starter catalogue products, product details, cart, checkout, order tracking, customer account, admin product and order management.
- Store selling price = manually entered base price × 1.05 (5% markup).
- WhatsApp ordering number: 0541251248.

## Important
- Product pictures are crops from the reference screenshot and are demonstration imagery; replace them with your own licensed product photographs.
- Sample prices are not current Jumia prices. You manually update the base price in Admin; the site calculates the 5% markup.
- Moolre is not connected to live payment yet. The MoMo option records the order but does not charge a wallet. Configure the current Moolre API, credentials, server-side verification and callback handling before accepting live MoMo payments.
- Delivery fee is not automatically calculated; confirm it with the customer.
- For production, use HTTPS, CSRF protection, rate limiting, persistent storage, backups and a production WSGI server. SQLite is a starter database.

## Vercel preview deployment
This project includes `api/index.py` and `vercel.json` for a Vercel Flask deployment.
Import the GitHub repository into Vercel and deploy with the default Python detection.
Set `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` in Vercel Project Settings > Environment Variables.

**Database warning:** this starter uses SQLite. Vercel serverless function storage is not persistent, so registrations, products, and orders may disappear or differ between function instances. Treat this deployment as a visual/demo preview only. Before accepting real orders, migrate SQLite to a managed persistent database (for example PostgreSQL) and update the app's database connection.
