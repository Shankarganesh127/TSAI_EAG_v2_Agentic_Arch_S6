
class memory:
    """
    Candidate data storage system.
    """
    def __init__(self):
        self.facts = []
        
    def store(self,fact: str):
        """
        Store candidate data.

        Args:
            facts: Candidate information in string format.

        Returns:
            dict with stored candidate data
        """
        self.facts.append(fact)
        
    def recall(self):
        """
        Retrieve all stored candidate data.

        Returns:
            list of stored candidate data
        """
        return self.facts
        