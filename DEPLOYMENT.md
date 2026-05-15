# 🚀 Deploy NexusAI to Render (Free)

## Prerequisites
- GitHub account
- Groq API key (get from https://console.groq.com/keys)
- Aiven PostgreSQL database (free tier available)

---

## Step-by-Step Deployment

### 1️⃣ Push Your Code to GitHub

```bash
# Initialize git (if not already done)
git init

# Add all files
git add .

# Commit
git commit -m "Initial commit - NexusAI chatbot"

# Create a new repository on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
git branch -M main
git push -u origin main
```

---

### 2️⃣ Set Up Aiven PostgreSQL (Free)

1. Go to https://aiven.io/
2. Sign up for free account
3. Click **"Create Service"**
4. Select **PostgreSQL**
5. Choose **Free Plan** (1 CPU, 1GB RAM, 5GB storage)
6. Select a region close to you
7. Click **"Create Service"** (takes 2-3 minutes)
8. Once running, go to **"Overview"** tab
9. Copy the **Service URI** (looks like: `postgresql://avnadmin:password@host:port/defaultdb?sslmode=require`)
10. Save this - you'll need it for Render

---

### 3️⃣ Deploy to Render

1. Go to https://render.com/
2. Sign up with your GitHub account
3. Click **"New +"** → **"Web Service"**
4. Connect your GitHub repository
5. Configure the service:
   - **Name**: `nexusai-chatbot` (or any name)
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Instance Type**: **Free**

6. Click **"Advanced"** and add environment variables:
   - `DATABASE_URL` = Your Aiven PostgreSQL Service URI
   - `GROQ_API_KEY` = Your Groq API key
   - `SECRET_KEY` = Any random string (e.g., `my-super-secret-key-12345`)

7. Click **"Create Web Service"**

---

### 4️⃣ Initialize Database

After deployment completes:

1. In Render dashboard, go to your service
2. Click **"Shell"** tab (opens a terminal)
3. Run:
   ```bash
   python db_setup.py
   ```
4. You should see: "Tables created successfully"

---

### 5️⃣ Access Your App

Your app will be live at: `https://nexusai-chatbot.onrender.com`

**Note**: Free tier sleeps after 15 minutes of inactivity. First request after sleep takes ~30 seconds to wake up.

---

## 🎉 You're Done!

Your NexusAI chatbot is now live and accessible worldwide!

---

## Troubleshooting

### Database Connection Error
- Make sure `DATABASE_URL` includes `?sslmode=require` at the end
- Verify the password is correct (Aiven passwords can be reset)

### App Won't Start
- Check Render logs: Dashboard → Your Service → Logs
- Verify all environment variables are set

### Groq API Error
- Verify your `GROQ_API_KEY` is correct
- Check you have credits at https://console.groq.com/

---

## Alternative Free Hosting Options

### Option 2: Railway.app
- Similar to Render
- Also has free PostgreSQL
- Visit: https://railway.app/

### Option 3: Fly.io
- More technical setup
- Good free tier
- Visit: https://fly.io/

---

## Cost Breakdown (All Free!)

| Service | Cost | Limits |
|---------|------|--------|
| Render Web Service | **FREE** | 750 hours/month, sleeps after 15min |
| Aiven PostgreSQL | **FREE** | 5GB storage, 1GB RAM |
| Groq API | **FREE** | Generous free tier |
| **Total** | **$0/month** | Perfect for personal projects |

---

## Need Help?

- Render Docs: https://render.com/docs
- Aiven Docs: https://docs.aiven.io/
- Groq Docs: https://console.groq.com/docs/
