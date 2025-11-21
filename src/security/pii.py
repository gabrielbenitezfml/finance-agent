from typing import Tuple, Dict
from gliner import GLiNER

class PIIGuard:
    def __init__(self, model_name: str = "urchade/gliner_small-v2.1"):
        # Load GLiNER model. 
        # Note: This downloads the model on first run.
        self.model = GLiNER.from_pretrained(model_name)
        self.labels = ["PERSON", "EMAIL", "PHONE_NUMBER", "CREDIT_CARD", "API_KEY"]

    def sanitize(self, text: str) -> Tuple[str, Dict[str, str]]:
        """
        Sanitizes text by replacing PII entities with placeholders.
        Returns the sanitized text and a mapping to restore the original values.
        """
        entities = self.model.predict_entities(text, self.labels)
        
        # Sort entities by start index in reverse order to replace without messing up indices
        entities.sort(key=lambda x: x['start'], reverse=True)
        
        sanitized_text = text
        restore_map = {}
        
        # Use a counter to handle multiple entities of the same type
        type_counts = {}

        for entity in entities:
            entity_text = entity['text']
            label = entity['label']
            
            # Create unique placeholder
            count = type_counts.get(label, 0) + 1
            type_counts[label] = count
            placeholder = f"<{label}_{count}>"
            
            # Replace in text (using string slicing based on entity positions)
            start, end = entity['start'], entity['end']
            sanitized_text = sanitized_text[:start] + placeholder + sanitized_text[end:]
            
            # Store in map
            restore_map[placeholder] = entity_text
            
        return sanitized_text, restore_map

    def restore(self, text: str, restore_map: Dict[str, str]) -> str:
        """
        Restores the original text using the restore_map.
        """
        restored_text = text
        # Iterate through the map and replace placeholders
        for placeholder, original_value in restore_map.items():
            restored_text = restored_text.replace(placeholder, original_value)
        return restored_text

