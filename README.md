# Pet Station — Premium Edition

A polished Streamlit pet-care prototype with:
- User registration and sign-in (PBKDF2 password hashing)
- Multiple pet profiles and photo uploads
- Nutrition and everyday care guidance
- Weight journal and chart
- Groq-powered educational AI companion
- Google Maps search for veterinary clinics and pet shops

## Deploy on Streamlit Community Cloud
1. Upload the contents of this folder to your GitHub repository (not the ZIP file).
2. Create a Streamlit Community Cloud app from that repository.
3. Set **Main file path** to `app.py`.
4. In App settings → Secrets, add:

```toml
GROQ_API_KEY = "your_real_key_here"
```

Never commit your real API key or `.streamlit/secrets.toml`.

## Important prototype limitations
Streamlit Community Cloud's local filesystem is not durable. SQLite accounts, weight history and uploaded photos may be lost when the app is restarted or redeployed. This version is suitable for testing, not permanent public user accounts. Before a public launch, migrate to hosted PostgreSQL, cloud image storage and production-grade authentication.

AI responses are educational and are not veterinary diagnosis or treatment. Verify all health and nutrition decisions with a licensed veterinarian.
