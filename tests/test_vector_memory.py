
from uuid import uuid4

from core.memory.vector_memory import VectorBusinessMemory

def test_vector_memory_rejects_exact_duplicate():

    memory = VectorBusinessMemory()

    business_id = (

        "test_vector_duplicate_"

        + uuid4().hex

    )

    insight = (

        "Customers complain about slow service "

        "on Friday evenings."

    )

    first_store = memory.store(

        business_id,

        insight,

    )

    second_store = memory.store(

        business_id,

        insight,

    )

    assert first_store is True

    assert second_store is False

def test_vector_memory_duplicate_is_case_and_whitespace_insensitive():

    memory = VectorBusinessMemory()

    business_id = (

        "test_vector_normalization_"

        + uuid4().hex

    )

    first_store = memory.store(

        business_id,

        "Saturday mornings are our busiest period.",

    )

    second_store = memory.store(

        business_id,

        "  SATURDAY MORNINGS ARE OUR BUSIEST PERIOD.  ",

    )

    assert first_store is True

    assert second_store is False

