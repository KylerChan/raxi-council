import random as ra

def randomize(mapping):
    items = list(mapping.items())
    ra.shuffle(items)

    randomized_mapping = {}
    id_to_model = {} # kept aside, never shown to evaluators
    counter = 1

    for model, value in items:
        response_id = f"model-{counter:02d}"
        randomized_mapping[response_id] = value
        id_to_model[response_id] = model
        counter += 1

    return randomized_mapping, id_to_model