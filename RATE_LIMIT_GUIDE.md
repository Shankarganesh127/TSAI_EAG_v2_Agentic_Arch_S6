# 🚨 Rate Limit Handling Guide

## What Happened?

You hit the **Gemini API rate limit**:
- **Model**: `gemini-2.0-flash-exp`
- **Limit**: 10 requests per minute
- **Error**: 429 - Quota exceeded

This is **NOT a bug** - it's a safety limit from Google to prevent API abuse.

---

## ✅ Fixed with Automatic Retry

I've added **smart retry logic** to handle rate limits gracefully:

### How It Works:

1. **Detects Rate Limit (429)**
   - Recognizes when you hit the quota
   
2. **Automatic Wait**
   - Waits 9-10 seconds (as suggested by Google)
   - Shows friendly message: `⏳ Rate limit hit (429). Waiting...`

3. **Auto Retry**
   - Retries up to 3 times automatically
   - You don't see errors anymore!

4. **User-Friendly Message**
   - If all retries fail: "Rate limit exceeded. Please wait a moment and try again."

---

## 📊 Rate Limits

| Model | Requests/Minute | Your Usage |
|-------|----------------|------------|
| gemini-2.0-flash-exp | 10 | You hit this! |
| gemini-2.0-flash-preview-image-generation | Higher | Switch to this |

---

## 🎯 Best Practices

### 1. **Slow Down Between Messages**
Wait 6+ seconds between chat messages to stay under the limit.

### 2. **Switch to Higher Quota Model**
Google suggests: `gemini-2.0-flash-preview-image-generation`

To switch, update `teacher_agent.py`:
```python
# Line ~141, change:
model = genai.GenerativeModel("gemini-2.0-flash-exp")

# To:
model = genai.GenerativeModel("gemini-2.0-flash-preview-image-generation")
```

### 3. **Monitor Your Usage**
- Chat logs show request timestamps
- Space out your testing

---

## 🛠️ Technical Details

### Retry Logic (in `teacher_agent.py`)

```python
async def generate_with_timeout(prompt, timeout=10, max_retries=3):
    for attempt in range(max_retries):
        try:
            # Try to call Gemini API
            response = await model.generate_content(prompt)
            return response
            
        except Exception as e:
            if "429" in str(e):  # Rate limit
                if attempt < max_retries - 1:
                    # Wait and retry
                    await asyncio.sleep(10)
                    continue
                else:
                    # All retries failed
                    raise Exception("Rate limit exceeded...")
```

### Benefits:
✅ **Automatic handling** - No manual intervention needed
✅ **User-friendly** - Shows waiting messages
✅ **Smart delays** - Uses Google's suggested retry time
✅ **Fail gracefully** - Clear error after 3 attempts

---

## 📝 What You'll See Now

### In Browser Chat:
```
You: Hello
[...typing indicator...]
🤖: Hi! How can I help you today?
```

If rate limited:
```
You: What is Python?
[...waiting longer than usual...]
🤖: Python is a programming language...
```

### In Logs (web_chat.log):
```
2025-11-15 11:30:00 - INFO - 🤖 Sending prompt to AI...
2025-11-15 11:30:01 - WARNING - ⏳ Rate limit hit (429). Waiting 10 seconds...
2025-11-15 11:30:11 - INFO - 🤖 Sending prompt to AI... (Retry 2/3)
2025-11-15 11:30:12 - INFO - ✅ AI response received (285 chars)
```

---

## 🎉 Summary

**Before:** Chat hung with cryptic 429 errors
**After:** Automatic retry with friendly waiting messages

The "hanging" you experienced was actually the app waiting for the rate limit to clear. Now it:
1. Detects the issue
2. Shows you what's happening
3. Waits the right amount of time
4. Retries automatically
5. Succeeds! 🎯

---

## 🚀 Ready to Test!

The web chat is running at: **http://localhost:5000**

Try sending messages - if you hit the rate limit again, you'll see the retry logic in action!

**Pro Tip:** Wait 6-10 seconds between messages to avoid rate limits entirely.
