def run_mcts_for_setup(original_player, board, possible_vertices, sims_per_vertex=50):
    # TODO: implement MCTS here
    import random
    return random.choice(list(possible_vertices.keys()))