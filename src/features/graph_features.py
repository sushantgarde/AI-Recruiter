"""
src/features/graph_features.py
==============================
Models inter-skill dependencies and company transition patterns to calculate 
structural structural proximity scores.
"""

import networkx as nx
from typing import List, Dict, Any

def extract_graph_features(pool: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Constructs a dynamic directed knowledge graph across the localized candidate pool.
    Extracts structural degree centrality metrics to identify rare or connected background patterns.
    """
    G = nx.DiGraph()
    features_list = []
    
    # Phase 1: Dynamically instantiate a structural network topological map
    for cand in pool:
        cand_id = cand.get("id")
        skills = [s.get("name", "").lower() for s in cand.get("skills", []) if s.get("name")]
        
        # Form structural directed linkages bridging co-occurring skills arrays
        for i in range(len(skills) - 1):
            G.add_edge(skills[i], skills[i+1], candidate=cand_id)
            
    # Calculate degree centrality profiles across nodes
    centrality_map = nx.degree_centrality(G) if G.number_of_nodes() > 0 else {}
    
    # Phase 2: Compute individual structural alignment records
    for cand in pool:
        skills = [s.get("name", "").lower() for s in cand.get("skills", [])]
        avg_centrality = 0.0
        
        if skills:
            total_cent = sum(centrality_map.get(s, 0.0) for s in skills)
            avg_centrality = total_cent / len(skills)
            
        features_list.append({
            "cand_id": cand.get("id"),
            "graph_centrality_affinity": float(avg_centrality),
            "graph_node_density_count": G.number_of_nodes()
        })
        
    return features_list