# Visexa AI WhatsApp Bot v4.0 - Multimodal Edition with Vector Knowledge Base

## 🎨 Revolutionary AI Features + Smart Vector-Powered Knowledge

An intelligent WhatsApp business assistant that combines **AI-powered image generation**, **vector-based knowledge retrieval**, **flight status tracking**, **30+ commands**, **mini-games**, **entertainment**, and **enhanced business tools** while maintaining its core mission of helping businesses adopt AI solutions.

### ✨ What's New in v4.0 - Multimodal Edition with Vector Knowledge

🧠 **Vector-Powered Knowledge Base** - Dynamic PDF-based knowledge with semantic search
📚 **Smart Document Processing** - Automatic PDF ingestion and chunking
🔍 **Semantic Search** - ChromaDB with OpenAI embeddings for accurate information retrieval
📖 **Source Citations** - Automatic citations with file names and page references
🎨 **AI Image Generation** - Create stunning images with OpenAI DALL-E, Stability AI, HuggingFace
✈️ **Flight Status Tracking** - Real-time flight information via AviationStack API
🖼️ **Smart Media Serving** - Automatic image delivery via WhatsApp
🤖 **Multiple AI Services** - Fallback system ensures images are always generated
🎯 **Natural Language** - "Create an image of..." or use `/image` commands
🎭 **Style Detection** - Automatically recognizes artistic styles from descriptions
📱 **WhatsApp Media** - Full integration with WhatsApp's media messaging
⚡ **Instant Commands** - Type `/` for immediate command suggestions
🎮 **Interactive Games** - Number guessing, trivia, math challenges, and riddles
🛠️ **Enhanced Business Tools** - Advanced ROI calculations and assessments
📊 **Real-time Web Search** - Current information at your fingertips

---

## 🧠 Vector-Powered Knowledge Base

### 📚 Dynamic Knowledge Management

Unlike traditional hardcoded knowledge systems, this bot uses a **vector-powered knowledge base** that:

- **Automatically processes PDFs** from the `knowledge_base/` folder
- **Semantic search** using ChromaDB and OpenAI embeddings
- **Dynamic updates** - just add/replace PDFs, no code changes needed
- **Source citations** - responses include file names and page references
- **Intelligent chunking** - optimal text segmentation for better retrieval

### 🔧 How to Update Knowledge

**Add/Update Knowledge:**
1. Place PDF files in the `knowledge_base/` folder
2. Restart the bot or trigger manual ingestion:
   ```bash
   curl -X POST http://localhost:3002/admin/ingest-knowledge-base
   ```
3. Bot automatically processes and indexes the content
4. No code changes required!

**Verify Knowledge Base:**
```bash
# Check status
curl http://localhost:3002/admin/knowledge-base-info

# Health check
curl http://localhost:3002/admin/knowledge-base-health

# Test search functionality
curl http://localhost:3002/admin/test-knowledge-search
```

### 📖 Knowledge Citation Format

When the bot uses information from PDFs, it automatically cites sources:
- `[visexa-company-overview.pdf p. 1]` - Single page
- `[pricing-guide.pdf pp. 3-5]` - Page range
- Multiple sources combined with proper attribution

---

## ✈️ Flight Status Tracking

### 🛫 Real-Time Flight Information

The bot now includes **comprehensive flight status tracking** powered by AviationStack API:

**Flight Status Examples:**
- `AA100` - American Airlines flight 100
- `DL1234 2024-08-20` - Delta flight with specific date
- `BA101` - British Airways flight status

**Route Search Examples:**
- `JFK to LAX` - New York to Los Angeles
- `DEL BOM` - Delhi to Mumbai flights
- `LHR JFK 2024-08-20` - London to New York with date

**Flight Features:**
- ✅ Real-time flight status and delays
- ✅ Departure/arrival times and gates
- ✅ Aircraft information
- ✅ Route and airline details
- ✅ Free tier optimization (1,000 calls/month)

**Setup Flight Status:**
1. Get free API key from [aviationstack.com](https://aviationstack.com)
2. Add to `.env` file:
   ```env
   AVIATIONSTACK_API_KEY=your_api_key_here
   ```
3. Restart the bot

---

## 🎨 Image Generation Features

### 🖌️ How to Generate Images

Simply ask naturally or use commands:

**Natural Language:**
- "Create an image of a sunset over mountains"
- "Draw me a futuristic robot"
- "Generate a logo for my company"
- "Make a realistic photo of a cat wearing sunglasses"

**Command Format:**
- `/image sunset over mountains`
- `/draw cartoon character with big eyes`
- `/art abstract painting with vibrant colors`
- `/picture professional business meeting`

### 🎭 Supported Styles

The bot automatically detects and applies styles:
- **Realistic/Photorealistic** - For lifelike images
- **Artistic/Painted** - For creative artwork
- **Cartoon/Animated** - For fun, colorful illustrations
- **Professional/Business** - For corporate imagery
- **Vintage/Retro** - For classic aesthetics
- **Modern/Minimalist** - For contemporary designs

### 📏 Image Sizes

Specify sizes in your request:
- **Small** (512x512) - "create a small image of..."
- **Large** (1792x1024) - "generate a large landscape..."
- **Square** (1024x1024) - Default size
- **Wide/Landscape** (1792x1024) - "create a wide image..."
- **Tall/Portrait** (1024x1792) - "make a tall poster..."

### 🔧 AI Services

**Primary:** OpenAI DALL-E 3 (highest quality)
**Secondary:** Stability AI (fast and reliable)
**Tertiary:** HuggingFace (open-source models)
**Fallback:** Custom placeholder generator (always available)

---

## 📱 Complete Command Reference

### ✈️ Flight Status Commands
- `AA100` - Check American Airlines flight 100
- `DL1234 2024-08-20` - Delta flight with date
- `JFK to LAX` - Route search New York to Los Angeles
- `flight help` - Flight command help
- `/flight BA101` - Command format for British Airways

### 🎨 Image Generation Commands
- `/image [description]` - Generate any image from text
- `/draw [sketch]` - Create artistic drawings and sketches
- `/art [style]` - Generate creative artwork and paintings
- `/picture [photo]` - Create photorealistic images
- `/generate [idea]` - Alternative image generation command
- `/create [vision]` - Another way to make images

### 📋 Basic Commands
- `/help` - Show all available commands with updated features
- `/start` - Enhanced welcome with all capabilities
- `/menu` - Main menu with all options including flight status
- `/info` - Detailed information about Visexa + vector knowledge

### 🎮 Entertainment Commands
- `/play [game]` - Access mini-games (guess, trivia, math)
- `/joke` - Get AI/business jokes with image suggestions
- `/quote` - Inspirational quotes for entrepreneurs
- `/fact` - Learn about AI, technology, and flight facts
- `/riddle` - Brain teasers and visual puzzles

### 💼 Business Commands
- `/search [query]` - Real-time web search with visual results
- `/roi [investment] [efficiency%] [cost%] [months]` - Calculate AI ROI
- `/industry [sector]` - Get industry-specific AI insights
- `/assess [size] [tech] [data] [budget]` - AI readiness assessment
- `/stock [symbol]` - Get stock market data with charts
- `/news` - Latest AI and technology news

### 🏢 Visexa Services (Vector-Powered Responses)
- `/pricing` - View all Visexa pricing plans (from PDF knowledge)
- `/tools` - Available AI tools including image generation
- `/demo` - Schedule personalized demonstration
- `/contact` - Global office contacts and information
- `/testimonials` - Customer success stories with visuals

### 🛠️ Utility Commands
- `/weather [city]` - Get weather with visual forecasts
- `/time` - Current time and office hours
- `/reminder [text]` - Set reminders with notifications
- `/translate [text]` - Translation services
- `/calculate [expression]` - Basic calculator with visual results

### ⚙️ Admin Commands
- `/reset` - Reset conversation, games, and image history
- `/status` - Show user statistics and system status
- `/history` - View recent conversation and interaction history

---

## 🎯 Usage Examples

### 🧠 Vector Knowledge Base in Action
```
User: What are Visexa's pricing plans?
Bot: Based on our documentation, Visexa offers three pricing plans:

     💰 **STARTER PLAN - $89/month:**
     • Up to 1,000 API calls monthly
     • 2 AI models included
     • Basic analytics dashboard
     • Email support
     [visexa-company-overview.pdf p. 1]

     🚀 **PROFESSIONAL PLAN - $269/month (Most Popular):**
     • Up to 10,000 API calls monthly
     • 5 AI models included
     • Advanced analytics and insights
     [visexa-company-overview.pdf p. 2]
     
     Want more details about any specific plan?
```

### ✈️ Flight Status Example
```
User: AA100
Bot: ✈️ **Flight Status for AA100**
     📅 Date: Today
     📊 Found 1 flight(s)
     ──────────────────────────────
     
     ✈️ **Flight AA100**
     🟢 **Status: Active**
     🏢 **Airline:** American Airlines
     
     📍 **From:** John F. Kennedy International Airport (JFK)
        📌 New York, United States
     📍 **To:** Los Angeles International Airport (LAX)
        📌 Los Angeles, United States
     
     ⏰ **Schedule:**
        🛫 Departure: 02:15 PM → 02:30 PM
        🛬 Arrival: 05:45 PM
        ⏱️ Duration: 6h 30m
```

### 🎨 Image Generation Example
```
User: create an image of a cute robot assistant
Bot: 🎨 Creating your image...
     
     ✅ Image Created Successfully!
     
     🤖 Generated by: OpenAI DALL-E 3
     🖼️ Prompt: cute robot assistant, friendly design, high quality
     🎭 Style: Realistic
     📏 Dimensions: 1024x1024
     
     🚀 Want another? Just describe something else!
```

---

## 🗂️ Enhanced Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   WhatsApp      │────│   FastAPI        │────│   Multimodal    │
│   (Twilio)      │    │   Server         │    │   Handler       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │                          │
                    ┌─────────────────┐    ┌─────────────────┐
                    │ Command Handler │────│  Game Engine    │
                    │  (30+ commands) │    │  (Mini-games)   │
                    └─────────────────┘    └─────────────────┘
                              │                          │
                    ┌─────────────────┐    ┌─────────────────┐
                    │ Vector Knowledge│────│ PDF Ingestion   │
                    │ Base (ChromaDB) │    │ Pipeline        │
                    └─────────────────┘    └─────────────────┘
                              │                          │
                    ┌─────────────────┐    ┌─────────────────┐
                    │ Image Generator │────│ Flight Status   │
                    │ (Multi-service) │    │ (AviationStack) │
                    └─────────────────┘    └─────────────────┘
                              │                          │
                    ┌─────────────────┐    ┌─────────────────┐
                    │   Media Server  │    │   Vis Agent     │
                    │ (/media/*.png)  │    │   (GPT-4)       │
                    └─────────────────┘    └─────────────────┘
                              │                          │
                    ┌─────────────────┐    ┌─────────────────┐
                    │   Redis         │    │  ChromaDB       │
                    │   (Sessions)    │    │  (Vectors)      │
                    └─────────────────┘    └─────────────────┘
```

---

## 🚀 Quick Start

### 1. Environment Setup
```env
# Required API Keys
OPENAI_API_KEY=sk-your_openai_api_key_here
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155552671

# Flight Status API (Optional)
AVIATIONSTACK_API_KEY=your_aviationstack_api_key

# Vector Knowledge Base Configuration
SIMILARITY_THRESHOLD=0.3
EMBEDDING_MODEL=text-embedding-3-large
MAX_CONTEXT_TOKENS=2000
KNOWLEDGE_FOLDER=./knowledge_base
CHUNK_SIZE=800
CHUNK_OVERLAP=150

# Optional Image Generation APIs (for redundancy)
STABILITY_API_KEY=your_stability_api_key
HUGGINGFACE_API_KEY=your_huggingface_api_key

# Web Search & Business Tools
SERPER_API_KEY=your_serper_api_key

# Vector Store Configuration (ChromaDB)
CHROMADB_HOST=chromadb
CHROMADB_PORT=8000
VECTOR_STORE_PATH=./chroma_data

# Redis Configuration
REDIS_HOST=redis
REDIS_PORT=6379

# Media Serving (Your public domain for image delivery)
BASE_URL=https://your-domain.com
```

### 2. Knowledge Base Setup
```bash
# Create knowledge base folder
mkdir knowledge_base

# Add your PDF files (example provided)
cp your-company-docs.pdf knowledge_base/

# The bot will automatically process PDFs on startup
```

### 3. Docker Deployment
```bash
# Build and start all services (includes ChromaDB for vectors)
docker-compose up --build -d

# Verify vector knowledge base
curl http://localhost:3002/admin/knowledge-base-health

# Test image generation
curl http://localhost:3002/admin/test-image-generation

# Check flight status setup
curl http://localhost:3002/admin/test-flight-status
```

### 4. Verification
```bash
# Check system health with all new features
curl http://localhost:3002/admin/health-check

# Test vector knowledge search
curl http://localhost:3002/admin/test-knowledge-search

# View knowledge base statistics
curl http://localhost:3002/admin/vector-store-stats

# Test multimodal functionality
curl http://localhost:3002/admin/test-multimodal
```

---

## 📊 Enhanced Admin Endpoints

### 🧠 Vector Knowledge Base Management
- `GET /admin/knowledge-base-info` - View indexed documents and statistics  
- `POST /admin/ingest-knowledge-base` - Process PDFs from knowledge_base/ folder
- `POST /admin/rebuild-knowledge-base` - Force rebuild entire knowledge base
- `GET /admin/knowledge-base-health` - Health check for vector components
- `POST /admin/test-knowledge-search` - Test search functionality
- `GET /admin/vector-store-stats` - ChromaDB statistics and configuration

### 🖼️ Image Generation Management
- `GET /admin/test-image-generation` - Test all image generation services
- `GET /admin/media-stats` - View generated media statistics
- `POST /admin/cleanup-media` - Clean up old generated images
- `GET /media/{filename}` - Serve generated media files
- `GET /media/{filename}/info` - Get media file information

### ✈️ Flight Status Management
- `GET /admin/test-flight-status` - Test flight API connection
- `GET /admin/flight-api-status` - Check AviationStack API health
- `GET /admin/supported-airlines` - List supported airline codes
- `GET /admin/supported-airports` - List supported airport codes

### 🤖 Multimodal Testing
- `GET /admin/test-multimodal` - Test complete multimodal pipeline
- `GET /admin/test-command-suggestions` - Test command discovery system
- `GET /admin/active-games` - View active games and interactions
- `POST /admin/reset-chat/{phone_number}` - Reset user session

### 📈 System Health
```json
{
  "status": "healthy",
  "version": "4.0.0",
  "services": {
    "twilio": "connected",
    "vector_knowledge_base": "32 chunks indexed",
    "chromadb": "healthy",
    "image_generation": "ready",
    "flight_status": "configured",
    "vis_agent": "initialized with vector knowledge"
  },
  "knowledge_base": {
    "type": "vector_powered",
    "total_chunks": 32,
    "source_files": ["visexa-company-overview.pdf"],
    "embedding_model": "text-embedding-3-large",
    "similarity_threshold": 0.3
  },
  "features": [
    "Vector-Powered Knowledge Base",
    "PDF Document Ingestion",
    "Semantic Search with Citations",
    "Flight Status Tracking",
    "AI Image Generation",
    "Multimodal Processing",
    "30+ Interactive Commands"
  ]
}
```

---

## 🎯 Business Value Enhancement

### 📈 Increased Engagement
- **Dynamic Knowledge Updates** - Add new PDFs without code changes
- **Accurate Information Retrieval** - Semantic search finds relevant content
- **Source Citations** - Users can verify information sources
- **Flight Status Integration** - Travel assistance increases utility
- **Visual Content Creation** - 10x longer conversations through multimedia

### 💰 Sales Benefits
- **Up-to-date Product Information** - Knowledge base reflects current offerings
- **Instant Expert Responses** - Vector search provides accurate, cited answers
- **Multi-modal Demonstrations** - Images, flight status, and comprehensive assistance
- **Professional Credibility** - Proper source citations build trust

### 🏆 Competitive Advantages
- **First WhatsApp bot** with vector-powered knowledge base
- **PDF-driven knowledge management** - no technical skills required
- **Multi-service reliability** - flight status, images, and knowledge all integrated
- **Professional AI assistant** suitable for enterprise use

---

## 🔧 Development Guide

### Adding New Knowledge

1. **Add PDF Files:**
```bash
# Simply add PDFs to the knowledge base folder
cp new-product-guide.pdf knowledge_base/
```

2. **Trigger Re-ingestion:**
```bash
# Manual trigger (optional - auto-triggered on startup)
curl -X POST http://localhost:3002/admin/ingest-knowledge-base
```

3. **Verify Integration:**
```bash
# Check if new content is indexed
curl http://localhost:3002/admin/knowledge-base-info

# Test search with new content
curl -X POST http://localhost:3002/admin/test-knowledge-search
```

### Configuring Vector Search

Update similarity threshold and other parameters in `.env`:
```env
SIMILARITY_THRESHOLD=0.3          # Lower = more results, higher = more precise
MAX_CONTEXT_TOKENS=2000           # Token budget for retrieved context
CHUNK_SIZE=800                    # Size of text chunks
CHUNK_OVERLAP=150                 # Overlap between chunks
```

### Adding Flight Airlines/Airports

Edit `app/flight_command_handler.py` to add new airline codes:
```python
self.airline_codes = {
    'AI': 'Air India',           # Add new airlines
    'QR': 'Qatar Airways',
    # ... existing airlines
}
```

---

## 🌟 Real-World Use Cases

### 📚 Knowledge Base Scenarios
```
Executive: What's included in the Professional plan?
Bot: Based on our latest pricing documentation:
     
     🚀 **PROFESSIONAL PLAN - $269/month (Most Popular):**
     • Up to 10,000 API calls monthly
     • 5 AI models included
     • Advanced analytics and insights
     • Priority support access
     • Custom model training capabilities
     [visexa-company-overview.pdf p. 2]
     
     This plan is ideal for growing companies. Would you like 
     to know about our Enterprise options?
```

### ✈️ Travel Assistance
```
Business Traveler: I'm flying DL1234 tomorrow
Bot: ✈️ **Flight DL1234 Status**
     🟢 **Status: Scheduled** 
     🏢 **Airline:** Delta Air Lines
     
     📍 **Route:** JFK → LAX
     ⏰ **Departure:** 08:30 AM (Terminal 4, Gate A12)
     ⏰ **Arrival:** 11:45 AM PST
     ⏱️ **Duration:** 6h 15m
     
     Have a great flight! ✈️
```

### 🎨 Creative Business Content
```
Marketing Team: Create a professional image for our AI presentation
Bot: 🎨 Here's your professional presentation image!
     
     📊 Perfect for business presentations
     🎯 Topic: AI in Business
     💼 Style: Professional, clean design
     📏 Size: 1792x1024 (Presentation format)
     
     Need more slides or want to discuss Visexa's 
     AI transformation services? Just ask!
```

---

## 📈 Analytics & Insights

### 🧠 Vector Knowledge Metrics
- **Search accuracy** - relevance scores and user satisfaction
- **Document coverage** - which PDFs are most referenced
- **Update frequency** - knowledge base refresh patterns
- **Citation tracking** - most referenced sources

### ✈️ Flight Status Usage
- **Popular routes** and airlines queried
- **Peak usage times** for travel assistance
- **API efficiency** and response times

### 🎨 Image Generation Stats
- **Generation success rate** by AI service
- **Popular styles** and image categories
- **User engagement** with visual content

---

## 🛡️ Security & Privacy Enhanced

### 🧠 Knowledge Base Security
- **Local vector storage** - sensitive data stays on your servers
- **PDF validation** - only approved documents are processed
- **Access controls** - admin endpoints for knowledge management
- **Audit logging** - track knowledge base updates and usage

### ✈️ Flight Data Privacy
- **No personal data storage** - flight queries are processed in real-time
- **API rate limiting** - prevents abuse of flight status services
- **Secure API handling** - flight keys managed through environment variables

---

## 🚨 Troubleshooting Enhanced

### 🧠 Vector Knowledge Base Issues

#### Knowledge Not Found
```bash
# Check if PDFs are being processed
curl http://localhost:3002/admin/knowledge-base-info

# Verify ChromaDB is running
docker-compose logs chromadb

# Check similarity threshold
curl http://localhost:3002/admin/vector-store-stats
```

#### PDFs Not Processing
```bash
# Trigger manual ingestion
curl -X POST http://localhost:3002/admin/rebuild-knowledge-base

# Check ingestion logs
docker-compose logs chatbot | grep "ingestion"

# Verify PDF files are readable
ls -la knowledge_base/
```

### ✈️ Flight Status Issues

#### Flight Not Found
```bash
# Test API connection
curl http://localhost:3002/admin/test-flight-status

# Check API key configuration
echo "AVIATIONSTACK_API_KEY: ${AVIATIONSTACK_API_KEY:0:10}..."

# Try different flight format
# Instead of "AA 100", use "AA100"
```

### 🎨 Image Generation Problems

#### Images Not Generating
```bash
# Test image services
curl http://localhost:3002/admin/test-image-generation

# Check API keys
echo "OpenAI: ${OPENAI_API_KEY:0:10}..."

# Monitor generation logs
docker-compose logs chatbot | grep "image"
```

---

## 📋 Enhanced Deployment Checklist

### Pre-Deployment
- [ ] OpenAI API key configured for embeddings and image generation
- [ ] ChromaDB service running for vector storage
- [ ] Knowledge base folder created with PDF files
- [ ] Flight status API key configured (optional)
- [ ] Stability AI/HuggingFace keys (optional for image redundancy)
- [ ] BASE_URL set to your public domain
- [ ] All required environment variables configured

### Vector Knowledge Setup
- [ ] Test PDF ingestion (`/admin/ingest-knowledge-base`)
- [ ] Verify vector search (`/admin/test-knowledge-search`)
- [ ] Check ChromaDB health (`/admin/vector-store-stats`)
- [ ] Confirm source citations in responses
- [ ] Validate similarity threshold settings

### Flight Status Setup
- [ ] AviationStack API key added to environment
- [ ] Test flight status API (`/admin/test-flight-status`)
- [ ] Verify popular airline/airport codes
- [ ] Check rate limiting configuration
- [ ] Test flight command formats

### Image Generation Setup  
- [ ] Test image generation (`/admin/test-image-generation`)
- [ ] Verify media serving (`/media/test.png`)
- [ ] Check multimodal pipeline (`/admin/test-multimodal`)
- [ ] Confirm WhatsApp media delivery
- [ ] Set up automatic media cleanup

### Production Readiness
- [ ] SSL certificate for secure media serving
- [ ] Vector database backup strategy
- [ ] Knowledge base update procedures documented
- [ ] Monitoring for all AI service uptime
- [ ] Error alerting for knowledge base, flights, and images
- [ ] Rate limiting for API usage

---

## 📄 Migration from v3.x

### New Dependencies
```bash
# Vector store and PDF processing
pip install chromadb>=0.4.15
pip install pypdf>=3.17.0

# Flight status
pip install pytz>=2023.3

# Image generation enhancements  
pip install aiofiles>=23.0.0
pip install pillow>=10.0.0
```

### Configuration Updates
```env
# Add to your .env file

# Vector Knowledge Base
SIMILARITY_THRESHOLD=0.3
EMBEDDING_MODEL=text-embedding-3-large
KNOWLEDGE_FOLDER=./knowledge_base
CHROMADB_HOST=chromadb
CHROMADB_PORT=8000

# Flight Status (Optional)
AVIATIONSTACK_API_KEY=your_aviationstack_key

# Enhanced Image Generation
BASE_URL=https://your-domain.com
STABILITY_API_KEY=your_stability_key      # Optional
HUGGINGFACE_API_KEY=your_hf_key          # Optional
```

### Knowledge Base Migration
```bash
# 1. Create knowledge base folder
mkdir knowledge_base

# 2. Add your company PDFs
cp your-docs/*.pdf knowledge_base/

# 3. Remove old hardcoded knowledge (automatic)
# The new system automatically replaces hardcoded knowledge

# 4. Start with Docker (includes ChromaDB)
docker-compose up --build -d

# 5. Verify migration
curl http://localhost:3002/admin/knowledge-base-info
```

---

## 🌟 Future Roadmap

### v4.1 Planned Features
- 🎵 **Audio generation** for voice messages and music
- 🎬 **Video creation** from text descriptions
- 📄 **Document generation** with visual elements
- 🌐 **Multi-language** support for knowledge base and responses
- 🔄 **Knowledge base versioning** and rollback capabilities

### v4.2 Advanced Features
- 🎨 **Custom style training** for brand-specific imagery
- 📝 **PDF editing** and annotation capabilities
- 📊 **Advanced analytics** dashboard for knowledge usage
- 🎯 **A/B testing** for response effectiveness
- 🔗 **Integration APIs** for external knowledge sources

### Long-term Vision
- 🏢 **Enterprise knowledge libraries** with multi-tenant support
- 🤖 **AI design assistants** for complete creative workflows
- 📱 **Mobile app** with advanced knowledge management
- 🌐 **Platform expansion** to other messaging services
- 🧠 **Advanced AI reasoning** with knowledge graph integration

---

## 🤝 Contributing

### Development Setup for Vector Knowledge
```bash
# Clone and setup
git clone <repository-url>
cd visexa-whatsapp-bot
python -m venv venv
source venv/bin/activate

# Install with all new features
pip install -r requirements.txt

# Setup environment with vector database
cp .env.example .env
# Add your API keys including OpenAI for embeddings

# Create required directories
mkdir knowledge_base
mkdir generated_images
mkdir chroma_data

# Add sample knowledge
cp docs/sample.pdf knowledge_base/

# Run with vector database
docker-compose up -d chromadb redis
uvicorn app.main:app --reload --host 0.0.0.0 --port 3002
```

### Testing All Features
```bash
# Test vector knowledge base
curl -X POST http://localhost:3002/ \
  -d "From=whatsapp:+1234567890&Body=What are Visexa's pricing plans?"

# Test flight status
curl -X POST http://localhost:3002/ \
  -d "From=whatsapp:+1234567890&Body=AA100"

# Test image generation
curl -X POST http://localhost:3002/ \
  -d "From=whatsapp:+1234567890&Body=create an image of a sunset"

# Test multimodal pipeline
curl http://localhost:3002/admin/test-multimodal
```

---

## 📞 Support & Contact

### Technical Support
- 📧 **Email**: tech-support@visexa.com
- 💬 **WhatsApp**: Send "SUPPORT" to the bot for comprehensive help
- 🌐 **Documentation**: [docs.visexa.com/vector-knowledge](https://docs.visexa.com/vector-knowledge)
