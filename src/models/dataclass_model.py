import random
from dataclasses import dataclass, asdict

from src.utils import string_util, json_util


@dataclass
class DataClassModel:
    def dict(self, except_value=None) -> dict:
        except_value = except_value if isinstance(except_value, list) else [except_value]
        return {k: v for k, v in asdict(self).items() if v not in except_value}

    def list_value(self, except_value=None) -> list:
        except_value = except_value if isinstance(except_value, list) else [except_value]
        return [value for value in list(asdict(self).values()) if value not in except_value]

    def list_key(self, except_key=None) -> list:
        except_key = except_key if isinstance(except_key, list) else [except_key]
        return [key for key in list(asdict(self)) if key not in except_key]

    def string_list_value(self) -> str:
        return string_util.join_list_as_str(self.list_value())

    def random_values(self, amount=1, except_value=None) -> list:
        """
        Return a list of random value
        in case amount > len(list_value) -> return all the list_value + random other ones
        """
        result = (
            random.sample(self.list_value(except_value=except_value), k=amount) if amount < len(self.list_value())
            else self.list_value() + random.choices(self.list_value(), k=amount - len(self.list_value()))
        )

        return result

    def random_value(self, except_value=None) -> any:
        return random.choice(self.list_value(except_value=except_value))

    def get_key(self, value, default=None) -> str:
        result = json_util.get_dict_key(asdict(self), value, default=default)
        return result

    def get_value(self, value) -> str:
        result = json_util.get_dict_value(asdict(self), value)
        return result

    def get_keys(self, values) -> list:
        """
        Get the list keys of the list values
        """
        result = [self.get_key(v) for v in values]
        return result

    def len(self) -> int:
        return len(self.list_value())
