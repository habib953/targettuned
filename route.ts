import { NextResponse } from 'next/server';
import { scrapeWebsite } from '@/lib/scraper';
import { analyzeWebsiteContent } from '@/lib/ai';

export async function POST(req: Request) {
  try {
    const body = await req.json();
    const { url } = body;

    if (!url) {
      return NextResponse.json(
        { error: 'URL is required' },
        { status: 400 }
      );
    }

    // 1. Scrape the website
    console.log(`Scraping URL: ${url}`);
    const scrapedData = await scrapeWebsite(url);

    // 2. Analyze with AI
    console.log('Analyzing with AI...');
    const analysisResult = await analyzeWebsiteContent(scrapedData);

    // 3. Return the result
    return NextResponse.json(analysisResult, { status: 200 });

  } catch (error: any) {
    console.error('API Error:', error);
    return NextResponse.json(
      { error: error.message || 'An unexpected error occurred during analysis.' },
      { status: 500 }
    );
  }
}

// Optional: Handle unsupported methods
export async function GET() {
  return NextResponse.json({ error: 'Method not allowed' }, { status: 405 });
}
