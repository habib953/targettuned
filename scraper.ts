import * as cheerio from 'cheerio';

export interface ScrapedData {
  title: string;
  description: string;
  headings: string[];
  visibleText: string;
}

export async function scrapeWebsite(url: string): Promise<ScrapedData> {
  try {
    // Basic validation
    new URL(url);
    
    // Fetch the HTML content
    const response = await fetch(url, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch website: ${response.status} ${response.statusText}`);
    }

    const html = await response.text();
    const $ = cheerio.load(html);

    // Extract Basic Meta Data
    const title = $('title').text().trim();
    const description = $('meta[name="description"]').attr('content')?.trim() || 
                        $('meta[property="og:description"]').attr('content')?.trim() || '';

    // Extract Headings (important for understanding structure/offerings)
    const headings: string[] = [];
    $('h1, h2, h3').each((_, el) => {
      const text = $(el).text().trim();
      if (text) headings.push(text);
    });

    // Extract Visible Text (simplified - remove scripts, styles, etc.)
    $('script, style, noscript, iframe, img, svg, video').remove();
    // Get text from body, replace multiple spaces/newlines with single space
    const visibleText = $('body').text().replace(/\s+/g, ' ').trim().substring(0, 10000); // Limit to 10k chars for API limits

    return {
      title,
      description,
      headings: headings.slice(0, 20), // Limit number of headings
      visibleText,
    };
  } catch (error) {
    console.error(`Error scraping ${url}:`, error);
    throw new Error('Failed to scrape the provided URL. Please ensure it is a valid, publicly accessible website.');
  }
}
