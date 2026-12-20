# This file contains key settings for how the application runs.

# After editing this file, you must run the following command so the app picks up the changes:
#     mrr rebuild

# Everything else lives in core/config.py. Leave that alone unless you know
# what you're changing: some settings there need a re-ingest or re-embed.

# <===The Model===>

# The AI model that writes the answers. Only OpenAI models have been tested so far.
# Better models give more highly reasoned answers, will search the documents for longer and
# cost more per question.
# Costs below are estimates based on OpenAI's prices in December 2026 and experience:
# https://developers.openai.com/api/docs/pricing
# (be aware that the effort will also affect the price. Don't be shocked if you put Astra on high
# and it costs you more than $1 for a single question)
# To change model: put a # in front of the current MODEL line, and remove
# the # from the one you want. Only one MODEL line should be uncommented.

# Default - small and cheap. Absolutely fine for most questions and what was used in testing.
# (roughly $0.003-$0.005 per question)
MODEL_CHOICE = "openai-responses:gpt-6-luna"

# Mid-range - stronger reasoning and you will notice an uplift in the reasoning of the output.
# (roughly $0.02-$0.04 per question)
# MODEL = "openai-responses:gpt-6.1-terra"

# Large - very strong model and will give very highly reasoned answers but you will notice the extra cost.
# (roughly $0.04-$0.08 per question)
# MODEL = "openai-responses:gpt-6.2-sol"

# Top tier - OpenAI's strongest model. Expensive, not recommended.
# (roughly $0.20-$0.35 per question)
# MODEL = "openai-responses:gpt-6.3-astra"

# <===Agent Effor===>

# How long the model thinks before answering: "low", "medium" or "high".
# Higher gives more thorough answers but is slower and costs more per question.
REASONING_EFFORT_CHOICE = "medium"

# <===Reranker===>

# This is an extra step in the process where the agent searches the documents
# It makes a big impact on the accuracy of the searches meaning responses can be
# cheaper and better under some circumstances
# If you are running this on a machine with 8GB or less of RAM, this must be set to False.
# It should work on 12GB of RAM but it has only been tested on 16GB
# (your RAM will not have enough space for the embedding model and the reranking model)
USE_RERANKER_CHOICE = True

# You are welcome to explore core/config.py for other settings.
# Please note this is not documented however and you will be without guidance.
# changing the embedding model will require you to re-embed the entire database!
