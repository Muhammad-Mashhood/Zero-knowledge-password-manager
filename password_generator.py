"""
Secure Password Generator
Generates cryptographically strong random passwords
"""

import secrets
import string


class PasswordGenerator:
    """Generates secure random passwords"""
    
    @staticmethod
    def generate(length: int = 16, use_uppercase: bool = True, 
                use_lowercase: bool = True, use_digits: bool = True, 
                use_symbols: bool = True) -> str:
        """
        Generate a secure random password
        
        Args:
            length: Password length (minimum 8)
            use_uppercase: Include uppercase letters
            use_lowercase: Include lowercase letters
            use_digits: Include digits
            use_symbols: Include symbols
            
        Returns:
            Generated password
        """
        if length < 8:
            length = 8
        
        # Build character set
        chars = ""
        if use_uppercase:
            chars += string.ascii_uppercase
        if use_lowercase:
            chars += string.ascii_lowercase
        if use_digits:
            chars += string.digits
        if use_symbols:
            chars += string.punctuation
        
        if not chars:
            # Default to alphanumeric if no options selected
            chars = string.ascii_letters + string.digits
        
        # Generate password ensuring at least one character from each selected set
        password = []
        
        if use_uppercase:
            password.append(secrets.choice(string.ascii_uppercase))
        if use_lowercase:
            password.append(secrets.choice(string.ascii_lowercase))
        if use_digits:
            password.append(secrets.choice(string.digits))
        if use_symbols:
            password.append(secrets.choice(string.punctuation))
        
        # Fill the rest randomly
        for _ in range(length - len(password)):
            password.append(secrets.choice(chars))
        
        # Shuffle to avoid predictable patterns
        secrets.SystemRandom().shuffle(password)
        
        return ''.join(password)
    
    @staticmethod
    def generate_passphrase(word_count: int = 4, separator: str = "-") -> str:
        """
        Generate a memorable passphrase using random words
        
        Args:
            word_count: Number of words (minimum 3)
            separator: Character to separate words
            
        Returns:
            Generated passphrase
        """
        if word_count < 3:
            word_count = 3
        
        # Simple word list for passphrases
        words = [
            "amber", "brave", "charm", "delta", "eagle", "flame", "grace", "honor",
            "index", "jolly", "karma", "lunar", "magic", "noble", "ocean", "pearl",
            "quest", "royal", "storm", "tiger", "unity", "vivid", "wrist", "youth",
            "zebra", "arctic", "bronze", "cosmic", "dragon", "enigma", "falcon", "galaxy",
            "haven", "iconic", "jungle", "knight", "legend", "mystic", "nexus", "orbit",
            "phoenix", "quartz", "raven", "sapphire", "thunder", "vortex", "wizard", "zenith"
        ]
        
        # Select random words
        selected_words = [secrets.choice(words) for _ in range(word_count)]
        
        # Add random numbers for extra entropy
        selected_words.append(str(secrets.randbelow(9999)).zfill(4))
        
        return separator.join(selected_words)
    
    @staticmethod
    def calculate_strength(password: str) -> dict:
        """
        Calculate password strength
        
        Args:
            password: Password to evaluate
            
        Returns:
            Dictionary with strength metrics
        """
        length = len(password)
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_symbol = any(c in string.punctuation for c in password)
        
        # Calculate score
        score = 0
        if length >= 8:
            score += 1
        if length >= 12:
            score += 1
        if length >= 16:
            score += 1
        if has_upper:
            score += 1
        if has_lower:
            score += 1
        if has_digit:
            score += 1
        if has_symbol:
            score += 1
        
        # Determine strength level
        if score <= 2:
            strength = "Weak"
            color = "red"
        elif score <= 4:
            strength = "Fair"
            color = "orange"
        elif score <= 6:
            strength = "Good"
            color = "yellow"
        else:
            strength = "Strong"
            color = "green"
        
        return {
            'score': score,
            'max_score': 7,
            'strength': strength,
            'color': color,
            'length': length,
            'has_upper': has_upper,
            'has_lower': has_lower,
            'has_digit': has_digit,
            'has_symbol': has_symbol
        }
