    async def _vector_search(
        self,
        query: str,
        limit: int,
        collection: Optional[str],
        filters: Optional[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Perform vector search using dense embeddings.
        
        Args:
            query: User's query
            limit: Maximum number of documents to retrieve
            collection: Specific collection to search
            filters: Metadata filters to apply
            
        Returns:
            List of relevant documents with metadata
        """
        results = await self.storage.vector_search(
            query=query,
            limit=limit,
            collection=collection,
            filters=filters,
        )
        return results
        
    async def _hybrid_search(
        self,
        query: str,
        limit: int,
        collection: Optional[str],
        filters: Optional[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search combining dense and sparse retrieval.
        
        Args:
            query: User's query
            limit: Maximum number of documents to retrieve
            collection: Specific collection to search
            filters: Metadata filters to apply
            
        Returns:
            List of relevant documents with metadata
        """
        # Get results from vector search (dense embeddings)
        vector_results = await self._vector_search(
            query=query,
            limit=limit * 2,  # Get more results for reranking
            collection=collection,
            filters=filters,
        )
        
        # Get results from keyword search (sparse retrieval)
        keyword_results = await self.storage.keyword_search(
            query=query,
            limit=limit * 2,  # Get more results for reranking
            collection=collection,
            filters=filters,
        )
        
        # Combine and rerank results
        combined_results = self._rerank_hybrid_results(
            query=query,
            vector_results=vector_results,
            keyword_results=keyword_results,
            limit=limit,
        )
        
        return combined_results
        
    def _rerank_hybrid_results(
        self,
        query: str,
        vector_results: List[Dict[str, Any]],
        keyword_results: List[Dict[str, Any]],
        limit: int,
    ) -> List[Dict[str, Any]]:
        """
        Rerank and merge results from different retrieval methods.
        
        Args:
            query: Original query
            vector_results: Results from vector search
            keyword_results: Results from keyword search
            limit: Maximum number of results to return
            
        Returns:
            Reranked and merged results
        """
        # Create a merged set to avoid duplicates
        seen_ids = set()
        merged_results = []
        
        # Helper function to add a result if not seen
        def add_if_not_seen(result):
            doc_id = result.get("id")
            if doc_id not in seen_ids:
                seen_ids.add(doc_id)
                merged_results.append(result)
        
        # First add high-confidence vector results
        for result in vector_results:
            if result.get("score", 0) > 0.75:  # High confidence threshold
                add_if_not_seen(result)
                
        # Then add high-confidence keyword results
        for result in keyword_results:
            if result.get("score", 0) > 0.6:  # High confidence threshold
                add_if_not_seen(result)
                
        # Add remaining results alternating between sources
        remaining_vector = [r for r in vector_results if r.get("id") not in seen_ids]
        remaining_keyword = [r for r in keyword_results if r.get("id") not in seen_ids]
        
        # Interleave the remaining results
        for i in range(max(len(remaining_vector), len(remaining_keyword))):
            if i < len(remaining_vector):
                add_if_not_seen(remaining_vector[i])
            if i < len(remaining_keyword):
                add_if_not_seen(remaining_keyword[i])
                
        # Return the top results up to the limit
        return merged_results[:limit]
        
    def _get_cache_key(
        self,
        query: str,
        limit: int,
        collection: Optional[str],
        filters: Optional[Dict[str, Any]],
    ) -> str:
        """
        Generate a cache key for RAG retrieval.
        
        Args:
            query: User's query
            limit: Maximum number of documents to retrieve
            collection: Specific collection to search
            filters: Metadata filters to apply
            
        Returns:
            Cache key string
        """
        # Normalize query by lowercasing and removing extra whitespace
        normalized_query = " ".join(query.lower().split())
        
        # Create a string representation of the parameters
        key_parts = [
            f"query:{normalized_query}",
            f"limit:{limit}",
            f"collection:{collection or 'default'}",
        ]
        
        # Add filters if present
        if filters:
            filter_str = json.dumps(filters, sort_keys=True)
            key_parts.append(f"filters:{filter_str}")
            
        # Join parts and hash to create the final key
        key_string = "|".join(key_parts)
        return f"rag:{hashlib.md5(key_string.encode()).hexdigest()}"