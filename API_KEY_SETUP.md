# API Key Setup Instructions

## Your Claude API Key

Your Claude API key has been provided separately for security reasons.

### Setup Steps:

1. **Copy the environment template:**
   ```bash
   cp .env.example .env
   ```

2. **Add your Claude API key to `.env`:**

   Replace `your-claude-api-key-here` with the API key that was provided to you:
   ```
   CLAUDE_API_KEY=sk-ant-api03-[rest-of-your-key]
   ```

   The full API key was provided in your project request.

3. **Generate other required secrets:**
   ```bash
   # Generate secret keys
   SECRET_KEY=$(openssl rand -hex 32)
   JWT_SECRET_KEY=$(openssl rand -hex 32)
   ENCRYPTION_KEY=$(openssl rand -base64 32 | head -c 32)

   # Add these to your .env file
   ```

4. **Start the platform:**
   ```bash
   docker-compose up -d
   ```

## Security Notes

- **Never commit** `.env` files
- Keep your API key secure
- Rotate keys regularly
- Use different keys for production

## Need the API Key Again?

Refer to the original project request or contact your administrator.
