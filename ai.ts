import OpenAI from 'openai';

// Initialize OpenAI client
// Note: Requires OPENAI_API_KEY environment variable
const openai = new OpenAI({
  apiKey: process.env.OPENAI_API_KEY || '',
});

export interface AnalysisResult {
  company_name: string;
  industry: string;
  summary: string;
  possible_problems: string[];
  opportunities: string[];
}

export async function analyzeWebsiteContent(scrapedData: { title: string, description: string, headings: string[], visibleText: string }): Promise<AnalysisResult> {
  if (!process.env.OPENAI_API_KEY) {
    throw new Error('OpenAI API key is not configured.');
  }

  const prompt = `
You are an expert business analyst and sales strategist. I will provide you with scraped data from a company's website.
Your task is to analyze this data and extract key information to help personalize a cold outreach message.

Please analyze the following website content:
Title: ${scrapedData.title}
Description: ${scrapedData.description}
Headings:
${scrapedData.headings.join('\n')}

Content Snippet:
${scrapedData.visibleText.substring(0, 4000)} // Ensure it fits within token limits

Based on this information, provide a structured analysis in JSON format based exactly on this schema:
{
  "company_name": "The name of the company",
  "industry": "The specific industry or niche they operate in",
  "summary": "A concise 2-3 sentence summary of what the company does, their main product/service, and their target audience",
  "possible_problems": ["Identify 2-3 potential pain points, inefficiencies, or challenges this company or their website might be facing based on their offerings or lack thereof"],
  "opportunities": ["Suggest 2-3 specific ways our B2B SaaS solutions could potentially help them improve, grow, or solve the identified problems"]
}

Return ONLY the raw JSON object. Do not include markdown formatting like \`\`\`json.
`;

  try {
    const completion = await openai.chat.completions.create({
      model: 'gpt-4o-mini', // Use a standard, fast model
      messages: [
        { role: 'system', content: 'You are a helpful assistant that outputs strictly valid JSON.' },
        { role: 'user', content: prompt }
      ],
      response_format: { type: 'json_object' },
      temperature: 0.2, // Low temperature for more deterministic output
    });

    const responseContent = completion.choices[0]?.message?.content;
    
    if (!responseContent) {
       throw new Error('No response from OpenAI');
    }

    const parsedData = JSON.parse(responseContent) as AnalysisResult;
    return parsedData;

  } catch (error) {
    console.error('Error analyzing content with AI:', error);
    throw new Error('Failed to analyze website content with AI.');
  }
}
