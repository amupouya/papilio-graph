SHOW CONSTRAINTS YIELD type, entityType, labelsOrTypes, properties
WHERE (type CONTAINS 'UNIQUENESS' OR type IN ['NODE_KEY', 'RELATIONSHIP_KEY'])
  AND size(labelsOrTypes) = 1 AND size(properties) = 1
RETURN entityType, labelsOrTypes[0], properties[0]
