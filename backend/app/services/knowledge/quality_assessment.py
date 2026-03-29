    async def _assess_timeliness(self, node: KnowledgeNode) -> QualityMetrics:
        """评估时效性"""
        details = {}
        suggestions = []
        
        metadata = node.metadata
        current_time = time.time()
        
        # 创建时间
        created_at = metadata.get('created_at', current_time)
        
        # 最后更新时间
        updated_at = metadata.get('updated_at', created_at)
        
        # 计算时间差（月为单位）
        months_since_created = (current_time - created_at) / (30 * 24 * 3600)
        months_since_updated = (current_time - updated_at) / (30 * 24 * 3600)
        
        # 基于知识类型调整时效性评估
        knowledge_type = node.knowledge_type
        
        if knowledge_type == KnowledgeType.TROUBLESHOOTING:
            # 故障诊断知识，时效性要求较高
            if months_since_updated <= 3:
                timeliness_score = 1.0
            elif months_since_updated <= 6:
                timeliness_score = 0.8
            elif months_since_updated <= 12:
                timeliness_score = 0.6
            else:
                timeliness_score = 0.3
                suggestions.append("故障诊断知识已较久未更新，建议验证方法的有效性")
        
        elif knowledge_type == KnowledgeType.INTERFACE:
            # 接口文档，变化频率中等
            if months_since_updated <= 6:
                timeliness_score = 1.0
            elif months_since_updated <= 12:
                timeliness_score = 0.7
            elif months_since_updated <= 18:
                timeliness_score = 0.5
            else:
                timeliness_score = 0.3
                suggestions.append("接口文档可能已过时，建议检查接口变更")
        
        else:
            # 其他类型知识，时效性要求相对较低
            if months_since_updated <= 12:
                timeliness_score = 1.0
            elif months_since_updated <= 24:
                timeliness_score = 0.7
            else:
                timeliness_score = 0.5
                suggestions.append("建议定期审查和更新内容")
        
        details['months_since_created'] = months_since_created
        details['months_since_updated'] = months_since_updated
        details['timeliness_score'] = timeliness_score
        
        return QualityMetrics(
            dimension=QualityDimension.TIMELINESS,
            score=timeliness_score,
            threshold=self.quality_thresholds[QualityDimension.TIMELINESS],
            details=details,
            suggestions=suggestions
        )
    
    async def _assess_connectivity(self, node: KnowledgeNode) -> QualityMetrics:
        """评估连通性"""
        details = {}
        suggestions = []
        
        # 直接关联数量
        direct_relationships = len(node.relationships)
        
        # 间接关联数量（二度关联）
        indirect_relationships = set()
        for related_id in node.relationships:
            if related_id in self.vector_service.knowledge_graph:
                related_node = self.vector_service.knowledge_graph[related_id]
                indirect_relationships.update(related_node.relationships)
        
        # 移除自身和直接关联
        indirect_relationships.discard(node.id)
        indirect_relationships -= set(node.relationships)
        indirect_count = len(indirect_relationships)
        
        # 计算连通性评分
        if direct_relationships >= 5:
            connectivity_score = 1.0
        elif direct_relationships >= 3:
            connectivity_score = 0.8
        elif direct_relationships >= 1:
            connectivity_score = 0.6
        else:
            connectivity_score = 0.2
            suggestions.append("缺少与其他知识的关联，建议建立相关链接")
        
        # 间接关联加分
        if indirect_count > 0:
            connectivity_score = min(connectivity_score + indirect_count * 0.05, 1.0)
        
        details['direct_relationships'] = direct_relationships
        details['indirect_relationships'] = indirect_count
        details['connectivity_score'] = connectivity_score
        
        return QualityMetrics(
            dimension=QualityDimension.CONNECTIVITY,
            score=connectivity_score,
            threshold=self.quality_thresholds[QualityDimension.CONNECTIVITY],
            details=details,
            suggestions=suggestions
        )
    
    async def _assess_usability(self, node: KnowledgeNode) -> QualityMetrics:
        """评估可用性"""
        details = {}
        suggestions = []
        
        content = node.content
        metadata = node.metadata
        
        # 可读性评估
        readability_score = 0.0
        
        # 段落结构
        paragraphs = content.split('\n\n')
        if len(paragraphs) > 1:
            readability_score += 0.2
        else:
            suggestions.append("建议将内容分段，提高可读性")
        
        # 列表和步骤
        if any(marker in content for marker in ['1.', '2.', '•', '-', '*']):
            readability_score += 0.3
        else:
            suggestions.append("建议使用列表或步骤格式，提高内容结构化")
        
        # 代码块或示例
        if any(marker in content for marker in ['```', '`', '示例', 'example']):
            readability_score += 0.3
        else:
            suggestions.append("建议添加代码示例或操作示例")
        
        # 长度适中性
        content_length = len(content)
        if 200 <= content_length <= 2000:
            readability_score += 0.2
        elif content_length < 200:
            suggestions.append("内容过于简短")
        else:
            suggestions.append("内容过长，建议分解为多个部分")
        
        # 难度标识
        difficulty = metadata.get('difficulty', '')
        if difficulty in ['easy', 'medium', 'hard']:
            usability_score = readability_score + 0.1
        else:
            usability_score = readability_score
            suggestions.append("建议标注难度等级")
        
        details['readability_score'] = readability_score
        details['content_length'] = content_length
        details['has_difficulty'] = bool(difficulty)
        
        return QualityMetrics(
            dimension=QualityDimension.USABILITY,
            score=min(usability_score, 1.0),
            threshold=self.quality_thresholds[QualityDimension.USABILITY],
            details=details,
            suggestions=suggestions
        )
    
    def _calculate_overall_score(self, dimension_scores: Dict[QualityDimension, QualityMetrics]) -> float:
        """计算总体评分"""
        total_score = 0.0
        
        for dimension, weight in self.dimension_weights.items():
            if dimension in dimension_scores:
                total_score += dimension_scores[dimension].score * weight
        
        return total_score

    async def _generate_optimization_recommendations(
        self, 
        node: KnowledgeNode, 
        dimension_scores: Dict[QualityDimension, QualityMetrics],
        overall_score: float
    ) -> List[OptimizationRecommendation]:
        """生成优化建议"""
        recommendations = []
        
        for dimension, metrics in dimension_scores.items():
            if metrics.score < metrics.threshold:
                # 根据不同维度生成不同的优化建议
                if dimension == QualityDimension.COMPLETENESS:
                    if metrics.details.get('content_score', 0) < 0.6:
                        recommendations.append(OptimizationRecommendation(
                            action=OptimizationAction.UPDATE_CONTENT,
                            priority=4,
                            description="扩充内容，添加更详细的说明和示例",
                            expected_improvement=0.3,
                            effort_level="medium",
                            metadata={"target_length": 500}
                        ))
                    
                    if len(metrics.details.get('missing_fields', [])) > 0:
                        recommendations.append(OptimizationRecommendation(
                            action=OptimizationAction.UPDATE_METADATA,
                            priority=3,
                            description=f"补充缺失的元数据: {', '.join(metrics.details['missing_fields'])}",
                            expected_improvement=0.2,
                            effort_level="low",
                            metadata={"missing_fields": metrics.details['missing_fields']}
                        ))
                
                elif dimension == QualityDimension.ACCURACY:
                    if metrics.details.get('days_since_update', 0) > 90:
                        recommendations.append(OptimizationRecommendation(
                            action=OptimizationAction.UPDATE_CONTENT,
                            priority=5,
                            description="内容已过时，需要验证和更新",
                            expected_improvement=0.4,
                            effort_level="high",
                            metadata={"last_update": metrics.details.get('days_since_update')}
                        ))
                
                elif dimension == QualityDimension.CONNECTIVITY:
                    if metrics.details.get('direct_relationships', 0) < 2:
                        recommendations.append(OptimizationRecommendation(
                            action=OptimizationAction.ESTABLISH_RELATIONSHIPS,
                            priority=3,
                            description="建立与相关知识的关联",
                            expected_improvement=0.3,
                            effort_level="medium",
                            metadata={"target_relationships": 3}
                        ))
                
                elif dimension == QualityDimension.USABILITY:
                    if metrics.details.get('readability_score', 0) < 0.5:
                        recommendations.append(OptimizationRecommendation(
                            action=OptimizationAction.IMPROVE_STRUCTURE,
                            priority=2,
                            description="改善内容结构，增加段落、列表和示例",
                            expected_improvement=0.25,
                            effort_level="low",
                            metadata={"structure_elements": ["paragraphs", "lists", "examples"]}
                        ))
        
        # 按优先级排序
        recommendations.sort(key=lambda x: x.priority, reverse=True)
        
        return recommendations
    
    async def _load_quality_history(self):
        """加载历史质量数据"""
        # 这里可以从数据库或文件加载历史数据
        # 暂时使用内存存储
        self.quality_history = {}
    
    async def _update_quality_history(self, knowledge_id: str, result: QualityAssessmentResult):
        """更新质量历史记录"""
        if knowledge_id not in self.quality_history:
            self.quality_history[knowledge_id] = []
        
        # 保存历史记录
        history_entry = {
            'timestamp': result.assessment_timestamp,
            'overall_score': result.overall_score,
            'dimension_scores': {dim.value: metrics.score for dim, metrics in result.dimension_scores.items()}
        }
        
        self.quality_history[knowledge_id].append(history_entry)
        
        # 只保留最近的20条记录
        if len(self.quality_history[knowledge_id]) > 20:
            self.quality_history[knowledge_id] = self.quality_history[knowledge_id][-20:]
    
    def _get_historical_trend(self, knowledge_id: str) -> Optional[Dict[str, float]]:
        """获取历史趋势"""
        if knowledge_id not in self.quality_history or len(self.quality_history[knowledge_id]) < 2:
            return None
        
        history = self.quality_history[knowledge_id]
        recent_scores = [entry['overall_score'] for entry in history[-5:]]
        
        if len(recent_scores) >= 2:
            trend = recent_scores[-1] - recent_scores[0]
            return {
                'trend': trend,
                'recent_average': mean(recent_scores),
                'variance': stdev(recent_scores) if len(recent_scores) > 1 else 0
            }
        
        return None

    async def batch_assess_quality(
        self, 
        knowledge_ids: Optional[List[str]] = None,
        filter_threshold: Optional[float] = None
    ) -> Dict[str, QualityAssessmentResult]:
        """批量质量评估"""
        await self.initialize()
        
        if knowledge_ids is None:
            knowledge_ids = list(self.vector_service.knowledge_graph.keys())
        
        results = {}
        
        for knowledge_id in knowledge_ids:
            try:
                result = await self.assess_knowledge_quality(knowledge_id)
                
                # 应用过滤阈值
                if filter_threshold is None or result.overall_score < filter_threshold:
                    results[knowledge_id] = result
                    
            except Exception as e:
                logger.error("Failed to assess knowledge", 
                           knowledge_id=knowledge_id, error=str(e))
                continue
        
        return results

    async def auto_optimize_knowledge(self, knowledge_id: str) -> Dict[str, Any]:
        """自动优化知识"""
        await self.initialize()
        
        # 首先进行质量评估
        assessment = await self.assess_knowledge_quality(knowledge_id, force_refresh=True)
        
        optimization_results = {
            'knowledge_id': knowledge_id,
            'initial_score': assessment.overall_score,
            'actions_taken': [],
            'final_score': assessment.overall_score,
            'improvement': 0.0
        }
        
        # 执行自动优化
        for recommendation in assessment.recommendations:
            if recommendation.effort_level == "low" and recommendation.priority >= 3:
                try:
                    success = await self._execute_optimization_action(knowledge_id, recommendation)
                    if success:
                        optimization_results['actions_taken'].append({
                            'action': recommendation.action.value,
                            'description': recommendation.description,
                            'expected_improvement': recommendation.expected_improvement
                        })
                except Exception as e:
                    logger.error("Failed to execute optimization action", 
                               action=recommendation.action, error=str(e))
        
        # 重新评估质量
        if optimization_results['actions_taken']:
            new_assessment = await self.assess_knowledge_quality(knowledge_id, force_refresh=True)
            optimization_results['final_score'] = new_assessment.overall_score
            optimization_results['improvement'] = (
                new_assessment.overall_score - assessment.overall_score
            )
        
        return optimization_results
    
    async def _execute_optimization_action(
        self, 
        knowledge_id: str, 
        recommendation: OptimizationRecommendation
    ) -> bool:
        """执行优化动作"""
        try:
            node = self.vector_service.knowledge_graph[knowledge_id]
            
            if recommendation.action == OptimizationAction.UPDATE_METADATA:
                # 更新元数据
                missing_fields = recommendation.metadata.get('missing_fields', [])
                for field in missing_fields:
                    if field == 'difficulty' and 'difficulty' not in node.metadata:
                        node.metadata['difficulty'] = 'medium'  # 默认难度
                    elif field == 'tags' and 'tags' not in node.metadata:
                        node.metadata['tags'] = []  # 默认空标签
                return True
            
            elif recommendation.action == OptimizationAction.IMPROVE_STRUCTURE:
                # 这里可以实现简单的结构优化
                logger.info("Structure improvement marked for knowledge", knowledge_id=knowledge_id)
                return True
            
            # 其他优化动作可以在后续版本中实现
            
        except Exception as e:
            logger.error("Failed to execute optimization action", error=str(e))
            return False
        
        return False


# 全局服务实例
_quality_assessment_service: Optional[KnowledgeQualityAssessment] = None


async def get_quality_assessment_service() -> KnowledgeQualityAssessment:
    """获取质量评估服务实例"""
    global _quality_assessment_service
    if _quality_assessment_service is None:
        _quality_assessment_service = KnowledgeQualityAssessment()
        await _quality_assessment_service.initialize()
    return _quality_assessment_service