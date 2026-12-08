# app/graph/graph.py
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage

from app.graph.state import AgentState,Intent
from app.documents.processor import DocumentProcessor
from app.tools.web_search import web_search
from langgraph.prebuilt import ToolNode, tools_condition
from langchain.agents import create_agent
from evaluation.models import RAGResponse
import functools, logging, time

log = logging.getLogger("dd_graph")
NO_EVIDENCE = "No relevant information was found in the uploaded documents."

def create_due_diligence_graph(processor_provider,checkpointer):

        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.15)
        tools = [web_search]
        llm_with_tools = llm.bind_tools(tools)

        team_agent = create_agent(
            model=llm,
            tools=[web_search],
        )

        market_agent = create_agent(
            model=llm,
            tools=[web_search],
        )

        # ====================== NODES ======================

        # def planner(state: AgentState):
        #     return {"next": "team_analyst"}

        def resilient(name, output_key):
            def deco(fn):
                @functools.wraps(fn)
                async def wrapper(state):
                    t0 = time.perf_counter()
                    try:
                        out = await fn(state)
                        log.info("node=%s ok seconds=%.1f", name, time.perf_counter() - t0)
                        return out
                    except Exception as e:
                        log.exception("node=%s failed", name)
                        return {output_key: None, "errors": {name: type(e).__name__}}
                return wrapper
            return deco

        def initial_node(state:AgentState):
             return {}

        def report_start_node(state:AgentState):
             return {}

        def rag_router(state: AgentState) -> str:  
             return "rag" if state["intent"] == Intent.RAG else "report"
             

        async def rag_node(state: AgentState):
            processor = processor_provider(state["session_id"])
            answer = await processor.ask(state["messages"][-1].content)
            return {"messages": [AIMessage(content=answer)]}
             
            #  return state

        async def team_analyst(state: AgentState):
            """Detailed Team Analysis"""


            processor = processor_provider(state["session_id"])
            
            # More targeted and detailed query
            docs = await processor.text_pipeline.hybrid_search(
                query="founders background experience track record previous companies leadership team gaps red flags",
                k=2
            )
            if docs.is_empty:
                 return {"team_assesment": NO_EVIDENCE}
            
            prompt = f"""
                You are a Senior VC Due Diligence Analyst.

                Company: {state['company_name']}

                Use the following document context as your PRIMARY source.

                Context:
                {docs.context}

                Only use web_search if:
                - founder information is missing
                - recent developments are required
                - information needs verification

                Focus on:
                - founders' backgrounds
                - previous successes/failures
                - complementary skills
                - leadership gaps
                - red flags

                Produce a detailed assessment.
                """

            result = await team_agent.ainvoke(
                {
                    "messages": [
                        HumanMessage(content=prompt)
                    ]
                }
            )

            return {
                "team_assessment": result["messages"][-1].content
            }

        async def market_analyst(state: AgentState):
            """Detailed Market & Competitive Analysis"""
            processor = processor_provider(state["session_id"])
            
            docs =await processor.text_pipeline.hybrid_search(
                query="market opportunity TAM SAM SOM growth trends customer pain points go-to-market strategy competitors differentiation",
                k=2
            )

            if docs.is_empty:
                return {"market_analysis": NO_EVIDENCE}

            
            prompt = f"""
                You are a Senior VC Due Diligence Analyst.

                Company: {state['company_name']}

                Use the following context as your PRIMARY source.

                Context:
                {docs.context}

                Only use web_search if:
                - market data is missing
                - competitor information is outdated
                - recent market developments are needed

                Focus on:
                - TAM/SAM/SOM
                - competitors
                - market timing
                - customer pain points
                - moat
                """

            result = await market_agent.ainvoke(
                {
                    "messages": [
                        HumanMessage(content=prompt)
                    ]
                }
            )

            return {
                "market_analysis": result["messages"][-1].content
            }

        async def financial_analyst(state: AgentState):
            """Detailed Financial Analysis"""
            processor = processor_provider(state["session_id"])
            
            docs = await processor.text_pipeline.hybrid_search(
                query="financials ARR revenue growth burn rate runway unit economics projections assumptions cap table",
                k=5
            )
            if docs.is_empty:
                 return {"financial_analysis": NO_EVIDENCE}

            
            prompt = f"""You are a senior VC Due Diligence Analyst.
            Perform detailed financial analysis and projection review.
            
            Company: {state['company_name']}
            Context from documents: {docs.context}

            Focus on:
            - Current financial health and key metrics
            - Unit economics and revenue model
            - Burn rate, runway, and capital efficiency
            - Reasonableness of future projections"""

            response = await llm.ainvoke(prompt)
            return {"financial_analysis": response.content}

        async def legal_analyst(state: AgentState):
            """Detailed Legal, IP & Compliance"""
            processor = processor_provider(state["session_id"])
            
            docs =await processor.text_pipeline.hybrid_search(
                query="legal structure cap table IP ownership patents compliance regulatory risks litigation",
                k=5
            )
            if docs.is_empty:
                 return {"legal_ip_review": NO_EVIDENCE}
            
            prompt = f"""You are a senior VC Due Diligence Analyst.
            Review legal, IP, ownership, and compliance risks.
    
            Company: {state['company_name']}
            Context from documents: {docs.context}

            Focus on:
            - Corporate structure and cap table cleanliness
            - IP ownership and protection
            - Regulatory and compliance risks
            - Any potential legal red flags"""

            response = await llm.ainvoke(prompt)
            return {"legal_ip_review": response.content}

        async def product_analyst(state: AgentState):
            """Detailed Product, Technology & Risks"""
            processor = processor_provider(state["session_id"])
            
            docs = await processor.text_pipeline.hybrid_search(
                query="product technology differentiation roadmap scalability technical risks operations key partnerships",
                k=5
            )
            if docs.is_empty:
                return {"product_tech_risks": NO_EVIDENCE}
            
            prompt = f"""You are a senior VC Due Diligence Analyst.
            Evaluate product, technology, operations, and associated risks.
       
            Company: {state['company_name']}
            Context from documents: {docs.context}

            Focus on:
            - Product viability and customer validation
            - Technical differentiation and moat
            - Scalability and operational setup
            - Major execution and technology risks"""

            response = await llm.ainvoke(prompt)
            return {"product_tech_risks": response.content}

        def quality_gate(state: AgentState):
            errs = state.get("errors", {})
            n_failed = len(errs)

            if n_failed >= len(ANALYSTS):         
                status = "failed"
            elif n_failed > 0:                     
                status = "partial"
            else:
                status = "complete"

            return {"report_status": status, "missing_sections": sorted(errs)}

        def after_gate(state: AgentState):
            return "report_failed" if state["report_status"] == "failed" else "synthesizer"

        # def synthesizer(state: AgentState):

        #     """Final Report Synthesis"""
        #     prompt = f"""You are a senior VC partner writing a final due diligence report.

        #     Company: {state['company_name']}

        #     1. Team and Leadership Assessment:
        #     {state.get('team_assessment', 'No data')}

        #     2. Market Opportunity and Competitive Analysis:
        #     {state.get('market_analysis', 'No data')}

        #     3. Financial Health and Projections:
        #     {state.get('financial_analysis', 'No data')}

        #     4. Legal, IP, and Compliance Review:
        #     {state.get('legal_ip_review', 'No data')}

        #     5. Product/Technology, Operations, and Risks:
        #     {state.get('product_tech_risks', 'No data')}

        #     Write a professional, balanced, and insightful final report."""

        #     response = llm.invoke(prompt)
            
        #     return {
        #         "final_report": response.content,
        #         "messages": [AIMessage(content=response.content)],
        #     }

        SECTIONS = {
            "team_analyst":      ("Team and Leadership Assessment", "team_assessment"),
            "market_analyst":    ("Market Opportunity and Competitive Analysis", "market_analysis"),
            "financial_analyst": ("Financial Health and Projections", "financial_analysis"),
            "legal_analyst":     ("Legal, IP, and Compliance Review", "legal_ip_review"),
            "product_analyst":   ("Product/Technology, Operations, and Risks", "product_tech_risks"),
        }

        def synthesizer(state: AgentState):
            errors = state.get("errors") or {}
            missing, blocks = [], []
            for i, (node, (title, key)) in enumerate(SECTIONS.items(), 1):
                body = state.get(key)
                if node in errors or not body:
                    missing.append(title)
                    blocks.append(f"{i}. {title}:\nNOT ASSESSED (analysis unavailable). Do not infer this section.")
                else:
                    blocks.append(f"{i}. {title}:\n{body}")
            sections = "\n\n".join(blocks)

            prompt = f"""You are a senior VC partner writing a final due diligence report.

                        Company: {state['company_name']}

                        {sections}

                        Write a professional, balanced, and insightful final report.
                        For any section marked NOT ASSESSED, say so clearly in a "Limitations" section and do not
                        draw conclusions that depend on it."""
            text = llm.invoke(prompt).content
            if missing:
                text = "> **Partial report.** Not assessed: " + ", ".join(missing) + "\n\n" + text
            return {"final_report": text, "messages": [AIMessage(content=text)]}
        
        def report_failed(state: AgentState):
                    msg = "The report could not be generated because critical analyses failed: " \
                        + ", ".join(state.get("missing_sections", []))
                    return {"final_report": msg, "messages": [AIMessage(content=msg)]}


        ANALYSTS = {
  
            "team_analyst":      (team_analyst,      "team_assessment"),
            "market_analyst":    (market_analyst,    "market_analysis"),
            "financial_analyst": (financial_analyst, "financial_analysis"),
            "legal_analyst":     (legal_analyst,     "legal_ip_review"),
            "product_analyst":   (product_analyst,   "product_tech_risks"),
        }


        workflow = StateGraph(AgentState)

        workflow.add_node("start_node",initial_node)
        workflow.add_node("rag_node",rag_node)

        workflow.add_node("quality_gate", quality_gate)
        workflow.add_node("report_failed", report_failed)

        workflow.add_node("synthesizer", synthesizer)
        workflow.add_node("report_start_node", report_start_node)

        workflow.add_edge(START, "start_node")
        workflow.add_conditional_edges("start_node",rag_router, {"rag": "rag_node", "report": "report_start_node"})

        workflow.add_edge("rag_node",END)

        for name, (fn, output_key) in ANALYSTS.items():
            workflow.add_node(name, resilient(name, output_key)(fn))
            workflow.add_edge("report_start_node", name)

        workflow.add_edge(list(ANALYSTS),"quality_gate")
        workflow.add_conditional_edges("quality_gate", after_gate, {"synthesizer": "synthesizer", "report_failed": "report_failed"})
        workflow.add_edge("synthesizer", END)
        workflow.add_edge("report_failed", END)

        # memory = MemorySaver()
        return workflow.compile(checkpointer=checkpointer)
