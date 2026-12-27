from datetime import datetime
import json
import re

from aisuit import Client

import research_tools
import utils

client = Client()

def find_references(task: str, model: str = "openai:gpt-4o", return_messages: bool = False):
  """Perform a research task using external tools (arxiv, tavily, wikipedia)."""

  prompt = f"""
  You are a research function with access to:
  - arxiv_tool: academic papers
  - tavily_tool: general web search (return JSON when asked)
  - wikipedia_tool: enclyclopedic summaries

  Task:
  {task}

  Today is {datetime.now().strftime('%Y-%m-%d')}.
  """.strip()

  messages = [{"role": "User", "contnet": prompt}]
  tools = [
    research_tools.arxiv_search_tool,
    research_tools.tavily_search_tool,
    research_tools.wikipedia_search_tool,
  ]
  
  try:
    response = client.chat.completions.create(
      model=model,
      messages=messages,
      tools=tools,
      tool_choice="auto",
      max_turns=5,
    )
    content = response.choices[0].message.content
    return (content, messages) if return_messages else content
  except Exception as e:
    return f"[Model Error: {e}]"

""" To test run the following, this task will retrieve two recent papers on developments in black hole science and display the results:
  research_task = "Find 2 recent papers about recent developments in black hole science"
  research_result = find_references(research_task)
  
  utils.print_html(
      research_result,
      title="Research Function Output"
  )
"""

""" Component level eval """
# List of preferred domains for Tavily results
TOP_DOMAINS = {
    # General reference / institutions / publishers
    "wikipedia.org", "nature.com", "science.org", "sciencemag.org", "cell.com",
    "mit.edu", "stanford.edu", "harvard.edu", "nasa.gov", "noaa.gov", "europa.eu",

    # CS/AI venues & indexes
    "arxiv.org", "acm.org", "ieee.org", "neurips.cc", "icml.cc", "openreview.net",

    # Other reputable outlets
    "elifesciences.org", "pnas.org", "jmlr.org", "springer.com", "sciencedirect.com",

    # Extra domains (case-specific additions)
    "pbs.org", "nova.edu", "nvcc.edu", "cccco.edu",

    # Well known programming sites
    "codecademy.com", "datacamp.com"
}

def evaluate_tavily_results(TOP_DOMAINS, raw: str,  min_ratio=0.4):
  """
    Evaluate whether plain-text research results mostly come from preferred domains.

    Args:
        TOP_DOMAINS (set[str]): Set of preferred domains (e.g., 'arxiv.org', 'nature.com').
        raw (str): Plain text or Markdown containing URLs.
        min_ratio (float): Minimum preferred ratio required to pass (e.g., 0.4 = 40%).

    Returns:
        tuple[bool, str]: (flag, markdown_report)
            flag -> True if PASS, False if FAIL
            markdown_report -> Markdown-formatted summary of the evaluation
  """
  # Extract URLs from the text
  url_pattern = re.compile(r'https?://[^\s\]\)>\}]+', flags=re.IGNORECASE)
  urls = url_patern.findall(raw)

  if not urls:
    return False,  """### Evaluation — Tavily Preferred Domains
No URLs detected in the provided text. 
Please include links in your research results.
"""
  # Count preferred vs total
  total = len(urls)
  preferred_count = 0
  details = []

  for url in urls:
    domain = url.split("/")[2]
    preferred = any(td in domain for td in TOP_DOMAINS)
    if preferred:
      preferred_count += 1
    details.append(f"-[url} -> {'✅ PREFERRED' if preferred else '❌ NOT PREFERRED'}")

  ratio = preferred_count / total iff total > 0 else 0.0
  flag = ratio >= min_ratio
  
  # Markdown report
  report = f"""
### Evaluation — Tavily Preferred Domains
- Total results: {total}
- Preferred results: {preferred_count}
- Ratio: {ratio:.2%}
- Threshold: {min_ratio:.0%}
- Status: {"✅ PASS" if flag else "❌ FAIL"}

**Details:**
{chr(10).join(details)}
"""
  return flag, report

""" Run the code to display sample preferred domains, the research results, and the evaluation summary (PASS/FAIL with details):
utils.print_html(json.dumps(list(TOP_DOMAINS)[:4], indent=2), title="Sample Trusted Domains")

utils.print_html("<h3>Research Results</h3>" + research_result, title="Research Results")

flag, report = evaluate_tavily_results(TOP_DOMAINS, research_result)
utils.print_html("<pre>" + report + "</pre>", title="<h3>Evaluation Summary</h3>")
"""
""" Sample trusted domains
[
  "sciencemag.org",
  "nvcc.edu",
  "arxiv.org",
  "openreview.net"
]
"""
""" Eval Summary
<pre>
### Evaluation — Tavily Preferred Domains
- Total results: 4
- Preferred results: 4
- Ratio: 100.00%
- Threshold: 40%
- Status: ✅ PASS

**Details:**
- https://arxiv.org/abs/2603.12919 → ✅ PREFERRED
- https://arxiv.org/pdf/2603.12919 → ✅ PREFERRED
- https://arxiv.org/abs/1104.3741 → ✅ PREFERRED
- https://arxiv.org/pdf/1104.3741 → ✅ PREFERRED
</pre>
"""
""" TAKEAWAYS
This shows how to evaluate the performance of one component: the find_references research step.
The component-level evaluation checked whether the retrieved URLs were in a predefined list of preferred domains.
This is an example of an objective evaluation with a clear per-example ground truth.
To build an evaluation set, you could design ~10 prompts covering different topics (astronomy, robotics, finance, etc.) and define preferred domains for each.
The percentage of retrieved sources that matched the list of preferred domains provides a useful metric to guide improvements, such as adjusting the prompt or tool parameters.
This approach is simpler and cheaper than evaluating full essays with reflection and rewrites, since you only focus on the web search component.
"""
  
    

