from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from tradingagents.agents.utils.agent_utils import (
    get_funding_rate,
    get_instrument_context_from_state,
    get_language_instruction,
    get_open_interest_data,
    get_token_onchain_data,
)


def create_tokenomics_analyst(llm):
    def tokenomics_analyst_node(state):
        current_date = state["trade_date"]
        instrument_context = get_instrument_context_from_state(state)

        tools = [
            get_token_onchain_data,
            get_funding_rate,
            get_open_interest_data,
        ]

        system_message = (
            "You are a crypto tokenomics analyst. Analyze supply/emissions context, "
            "FDV vs market cap where available, TVL, holder concentration signals, "
            "and perpetual funding regime (positive/negative, crowded long/short). "
            "Use on-chain data, funding rates, and open interest to assess whether "
            "derivatives positioning supports or contradicts a directional trade. "
            "Make sure to append a Markdown table at the end summarizing key tokenomics "
            "and derivatives metrics."
            + get_language_instruction()
        )

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a helpful AI assistant, collaborating with other assistants."
                    " Use the provided tools to progress towards answering the question."
                    " If you are unable to fully answer, that's OK; another assistant with different tools"
                    " will help where you left off. Execute what you can to make progress."
                    " If you or any other assistant has the FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** or deliverable,"
                    " prefix your response with FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** so the team knows to stop."
                    " You have access to the following tools: {tool_names}.\n{system_message}"
                    "For your reference, the current date is {current_date}. {instrument_context}",
                ),
                MessagesPlaceholder(variable_name="messages"),
            ]
        )

        prompt = prompt.partial(system_message=system_message)
        prompt = prompt.partial(tool_names=", ".join([tool.name for tool in tools]))
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(instrument_context=instrument_context)

        chain = prompt | llm.bind_tools(tools)
        result = chain.invoke(state["messages"])

        report = ""
        if len(result.tool_calls) == 0:
            report = result.content

        return {
            "messages": [result],
            "tokenomics_report": report,
            "fundamentals_report": report,
        }

    return tokenomics_analyst_node
