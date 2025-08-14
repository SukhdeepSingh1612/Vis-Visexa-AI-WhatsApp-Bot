# Visexa AI WhatsApp Bot

## 🤖 Overview

An intelligent WhatsApp business assistant for Visexa that helps potential customers understand AI solutions, provides real-time information, and naturally guides users toward Visexa's AI platform offerings.

**Vis**, the AI assistant, represents Visexa and combines conversational AI with business tools to provide comprehensive support for AI transformation inquiries.

## ✨ Key Features

### 🧠 AI Capabilities
- **GPT-4 Powered Conversations** - Natural, contextual responses
- **Real-time Web Search** - Current AI trends and market information via Serper API
- **Knowledge Base** - 30+ documents about Visexa and AI implementation
- **Business Tools** - ROI calculators, industry insights, readiness assessments
- **Session Management** - Persistent conversation history via Redis

### 🏢 Visexa Integration
- **Company Knowledge** - Complete information about Visexa's platform, pricing, and services
- **Sales-Oriented** - Naturally positions Visexa solutions based on customer needs
- **Customer Success Stories** - Integrated testimonials and case studies
- **Service Recommendations** - Guides users to appropriate Visexa plans

### 📱 WhatsApp Integration
- **Twilio Integration** - Production-ready WhatsApp Business API
- **Natural Conversations** - Contextual, sales-focused responses
- **Multi-tool Responses** - Combines web search, knowledge base, and business calculations

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   WhatsApp      │────│   FastAPI        │────│   Vis Agent     │
│   (Twilio)      │    │   Server         │    │   (GPT-4)       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │                          │
                              │                          │
                    ┌──────────────────┐    ┌─────────────────┐
                    │   Redis          │    │  Knowledge Base │
                    │   (Sessions)     │    │  (Visexa Info)  │
                    └──────────────────┘    └─────────────────┘
                              │                          │
                    ┌──────────────────┐    ┌─────────────────┐
                    │   ChromaDB       │    │  Business Tools │
                    │   (Vector DB)    │    │  (ROI, Industry)│
                    └──────────────────┘    └─────────────────┘
                                                       │
                                            ┌─────────────────┐
                                            │   Serper API    │
                                            │   (Web Search)  │
                                            └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- OpenAI API Key (GPT-4 access)
- Serper API Key (for web search)
- Twilio Account (for WhatsApp)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Visexa-whatsapp-bot
   ```

2. **Set up environment variables**
   Create a `.env` file:
   ```env
   # OpenAI Configuration
   OPENAI_API_KEY=your_openai_api_key

   # Twilio WhatsApp Configuration
   TWILIO_ACCOUNT_SID=your_twilio_account_sid
   TWILIO_AUTH_TOKEN=your_twilio_auth_token
   TWILIO_WHATSAPP_NUMBER=your_twilio_whatsapp_number

   # Redis Configuration
   REDIS_HOST=redis
   REDIS_PORT=6379
   REDIS_PASSWORD=

   # Web Search Configuration
   SERPER_API_KEY=your_serper_api_key
   ```

3. **Build and start the services**
   ```bash
   docker-compose up --build -d
   ```

4. **Initialize the knowledge base**
   ```bash
   curl -X POST http://localhost:3002/admin/init-knowledge-base
   ```

5. **Verify the setup**
   ```bash
   curl http://localhost:3002/admin/health-check
   ```

## 📋 API Endpoints

### Core Endpoints
- `POST /whatsapp-endpoint` - Main WhatsApp message handler
- `GET /` - Service information and capabilities
- `GET /admin/health-check` - System health status

### Admin Endpoints
- `POST /admin/init-knowledge-base` - Initialize Visexa knowledge
- `GET /admin/knowledge-base-info` - Knowledge base statistics
- `POST /admin/add-knowledge` - Add custom knowledge documents
- `GET /admin/test-web-search` - Test web search functionality
- `GET /admin/debug-web-search` - Debug web search issues

## 🔧 Configuration

### Visexa Knowledge Base
The bot includes comprehensive information about:
- **Company Overview** - Mission, vision, and platform description
- **Founder Information** - Sukhdeep Singh background
- **Pricing Plans** - Starter ($89), Professional ($269), Enterprise ($899)
- **Features & Tools** - Neural Processing, Lightning Fast, Enterprise Security
- **Global Offices** - Noida, Chandigarh, Vancouver
- **Customer Testimonials** - Success stories and case studies

### Business Tools
- **ROI Calculator** - AI investment return calculations
- **Industry Insights** - Sector-specific AI adoption data
- **Readiness Assessment** - Company AI implementation readiness
- **Stock Data** - Financial information via yfinance
- **Web Search** - Real-time information via Serper API

## 💬 Usage Examples

### Basic Conversation
```
User: "Hi, I need help with AI for my business"
Vis: "Hi! I'm Vis from Visexa. We help companies transform their operations with AI. What kind of business challenges are you looking to solve with AI?"
```

### Visexa Information
```
User: "Tell me about Visexa pricing"
Vis: "Visexa has three plans: Starter at $89/month (1,000 API calls, 2 AI models), Professional at $269/month (10,000 calls, 5 models, custom training), and Enterprise at $899/month (unlimited everything). Most customers love the Professional plan. What size is your business?"
```

### Web Search + Visexa Positioning
```
User: "What are the latest AI trends?"
Vis: "Based on recent news, companies are focusing on generative AI for automation and customer service. Visexa stays ahead of these trends - our platform includes all the latest AI capabilities like advanced analytics and custom model training. Want to see how we apply these trends?"
```

## 🔄 Chat Management

### Reset Conversations
```bash
# Reset specific user conversation
docker-compose exec chatbot python3 -c "
import redis
redis_conn = redis.Redis(host='redis', port=6379, password=None, db=0)
redis_conn.delete('vis_conversation_PHONE_NUMBER')
print('Conversation reset!')
"

# Reset all conversations
docker-compose exec chatbot python3 -c "
import redis
redis_conn = redis.Redis(host='redis', port=6379, password=None, db=0)
keys = redis_conn.keys('vis_conversation_*')
if keys: redis_conn.delete(*keys)
print('All conversations reset!')
"
```

## 🛠️ Development

### Project Structure
```
Visexa-whatsapp-bot/
├── app/
│   ├── main.py              # FastAPI application
│   ├── vis_agent.py         # Core AI agent logic
│   ├── business_tools.py    # ROI, industry tools, web search
│   ├── knowledge_base.py    # Visexa knowledge management
│   ├── openai_utils.py      # OpenAI API utilities
│   ├── redis_utils.py       # Redis connection
│   └── logger_utils.py      # Logging configuration
├── docker-compose.yml       # Service orchestration
├── Dockerfile              # Container configuration
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

### Adding Knowledge
```bash
# Add custom Visexa information
curl -X POST http://localhost:3002/admin/add-knowledge \
  -H "Content-Type: application/json" \
  -d '{
    "documents": ["Your custom Visexa information here"],
    "metadata": [{"source": "custom", "category": "Visexa_info"}],
    "source": "admin"
  }'
```

### Monitoring
```bash
# View real-time logs
docker-compose logs -f chatbot

# Check service status
docker-compose ps

# Monitor conversations
curl http://localhost:3002/admin/health-check
```

## 🔐 Security

- **Environment Variables** - Sensitive data stored in `.env`
- **API Key Management** - Secure handling of OpenAI and Serper keys
- **Session Isolation** - Redis-based conversation separation
- **Error Handling** - Graceful failure with user-friendly messages

## 🌟 Visexa Integration

The bot is specifically designed to:
- **Represent Visexa** - Clear company identification and branding
- **Generate Leads** - Natural conversation flow toward Visexa solutions
- **Qualify Prospects** - Understanding business needs and budget
- **Provide Value** - Helpful AI insights while showcasing Visexa capabilities
- **Drive Action** - Encouraging demos, trials, and consultations

## 📊 Analytics

Monitor performance through:
- **Health Check Endpoint** - System status and API connectivity
- **Knowledge Base Stats** - Document count and search performance
- **Conversation Metrics** - Via Redis conversation storage
- **Error Tracking** - Comprehensive logging system

## 🤝 Support

### Troubleshooting
1. **Web Search Not Working** - Check Serper API key configuration
2. **OpenAI Errors** - Verify API key and quota limits
3. **WhatsApp Issues** - Confirm Twilio webhook configuration
4. **Knowledge Base Empty** - Run knowledge base initialization

### Contact
- **Website**: [Visexa.com](https://www.visexa.com)
- **Founder**: Sukhdeep Singh
- **Offices**: Noida, Chandigarh, Vancouver
---

**Transform Your Business with AI** - Visexa WhatsApp Bot
