UNWIND $$rows AS row
OPTIONAL MATCH (source:$source_label {$source_key: row.source})
OPTIONAL MATCH (target:$target_label {$target_key: row.target})
CALL (row, source, target) {
  WITH row, source, target WHERE source IS NOT NULL AND target IS NOT NULL
  MERGE (source)-[edge:$relation_type {$edge_key: row.key}]->(target)
  SET edge += row.props
}
WITH row, source, target WHERE source IS NULL OR target IS NULL
RETURN row.offset, source IS NULL, target IS NULL ORDER BY row.offset
