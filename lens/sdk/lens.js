/**
 * 🔭 Lens SDK for Node.js
 * The Web God for AI Agents — JavaScript Edition
 *
 * npm install lens-sdk
 */

const https = require('https');
const http = require('http');
const { URL } = require('url');

const DEFAULT_BASE_URL = 'http://localhost:8080';

class Lens {
  /**
   * Create a Lens client instance
   * @param {Object} options
   * @param {string} options.baseUrl - Base URL of the Lens server (default: http://localhost:8080)
   * @param {number} options.timeout - Request timeout in ms (default: 30000)
   */
  constructor(options = {}) {
    this.baseUrl = (options.baseUrl || DEFAULT_BASE_URL).replace(/\/$/, '');
    this.timeout = options.timeout || 30000;
  }

  /**
   * Make an HTTP request
   * @private
   */
  async _request(method, path, body = null) {
    return new Promise((resolve, reject) => {
      const url = new URL(`${this.baseUrl}${path}`);
      const transport = url.protocol === 'https:' ? https : http;

      const options = {
        hostname: url.hostname,
        port: url.port,
        path: url.pathname + url.search,
        method,
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        timeout: this.timeout,
      };

      const req = transport.request(options, (res) => {
        let data = '';
        res.on('data', (chunk) => { data += chunk; });
        res.on('end', () => {
          try {
            resolve(JSON.parse(data));
          } catch (e) {
            resolve(data);
          }
        });
      });

      req.on('error', reject);
      req.on('timeout', () => {
        req.destroy();
        reject(new Error('Request timed out'));
      });

      if (body) {
        req.write(JSON.stringify(body));
      }
      req.end();
    });
  }

  /**
   * 🔍 Search the web
   * @param {string} query - Search query
   * @param {Object} options
   * @param {number} options.numResults - Number of results (1-50)
   * @param {string} options.engine - Search engine (duckduckgo, wikipedia, hackernews, reddit, stackoverflow, academic, google_news)
   * @param {string} options.searchType - Search type (web, images, news, videos, academic)
   * @param {string} options.timeRange - Time filter (d, w, m, y)
   * @returns {Promise<Object>} Search results
   */
  async search(query, options = {}) {
    const params = new URLSearchParams({
      q: query,
      n: options.numResults || 10,
    });
    if (options.engine) params.set('engine', options.engine);
    if (options.searchType) params.set('type', options.searchType);
    if (options.timeRange) params.set('time_range', options.timeRange);

    return this._request('GET', `/api/v1/search?${params.toString()}`);
  }

  /**
   * 📄 Extract clean content from a URL
   * @param {string} url - URL to extract
   * @param {Object} options
   * @param {boolean} options.includeHtml - Include HTML
   * @param {boolean} options.includeImages - Include images (default: true)
   * @returns {Promise<Object>} Extracted content
   */
  async extract(url, options = {}) {
    return this._request('POST', '/api/v1/extract', {
      url,
      include_html: options.includeHtml || false,
      include_images: options.includeImages !== false,
    });
  }

  /**
   * 🧠 Deep research on a topic
   * @param {string} query - Research query
   * @param {Object} options
   * @param {string} options.depth - Research depth (shallow, medium, deep)
   * @param {number} options.maxSources - Max sources to read
   * @param {boolean} options.includeAcademic - Include academic papers
   * @returns {Promise<Object>} Research report
   */
  async research(query, options = {}) {
    return this._request('POST', '/api/v1/research', {
      query,
      depth: options.depth || 'medium',
      max_sources: options.maxSources || null,
      include_academic: options.includeAcademic || false,
      summarize: true,
    });
  }

  /**
   * 🔗 Check if URLs are alive
   * @param {string|string[]} urls - URL(s) to check
   * @returns {Promise<Object>} Link status results
   */
  async checkLink(urls) {
    const urlList = Array.isArray(urls) ? urls : [urls];
    return this._request('POST', '/api/v1/check', { urls: urlList });
  }

  /**
   * 🏷️ Extract metadata from a URL
   * @param {string} url - URL to analyze
   * @returns {Promise<Object>} Metadata
   */
  async metadata(url) {
    return this._request('GET', `/api/v1/metadata?url=${encodeURIComponent(url)}`);
  }

  /**
   * 📝 Summarize text
   * @param {string} text - Text to summarize
   * @param {Object} options
   * @param {string} options.length - Summary length (brief, standard, detailed)
   * @param {number} options.maxSentences - Max sentences
   * @param {number} options.maxWords - Max words
   * @returns {Promise<Object>} Summary result
   */
  async summarize(text, options = {}) {
    return this._request('POST', '/api/v1/summarize', {
      text,
      length: options.length || 'standard',
      max_sentences: options.maxSentences || null,
      max_words: options.maxWords || null,
    });
  }

  /**
   * 💾 Get cache statistics
   * @returns {Promise<Object>} Cache stats
   */
  async cacheStats() {
    return this._request('GET', '/api/v1/cache/stats');
  }

  /**
   * 💾 Clear cache
   * @param {string} category - Optional category to clear
   * @returns {Promise<Object>} Clear result
   */
  async cacheClear(category = null) {
    const params = category ? `?category=${encodeURIComponent(category)}` : '';
    return this._request('DELETE', `/api/v1/cache${params}`);
  }

  /**
   * 🔧 Health check
   * @returns {Promise<Object>} Health status
   */
  async health() {
    return this._request('GET', '/api/v1/health');
  }
}

module.exports = { Lens };

// ══════════════════════════════════════════
// 🧪 Example Usage
// ══════════════════════════════════════════
if (require.main === module) {
  (async () => {
    const lens = new Lens({ baseUrl: 'http://localhost:8080' });

    console.log('🔭 Lens Node.js SDK Example\n');

    // Search
    console.log('🔍 Searching...');
    const searchResults = await lens.search('open source AI agents', { numResults: 5 });
    console.log(`Found ${searchResults.total_results} results:`);
    for (const r of searchResults.results || []) {
      console.log(`  📌 ${r.title}`);
      console.log(`  🔗 ${r.url}\n`);
    }

    // Extract
    console.log('📄 Extracting...');
    const extracted = await lens.extract('https://example.com');
    console.log(`  Title: ${extracted.title}`);
    console.log(`  Words: ${extracted.word_count}\n`);

    // Research
    console.log('🧠 Researching...');
    const report = await lens.research('quantum computing', { depth: 'shallow' });
    console.log(`  Summary: ${(report.summary || '').substring(0, 200)}...\n`);

    console.log('✅ Done!');
  })().catch(console.error);
}
