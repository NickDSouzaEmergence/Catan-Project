import math
import random
import copy
from training_headless import trainingHeadless
from board import *


class MCTSNode:
    def __init__(self,chosen_vertex, parent=None):
        self.chosen_vertex= chosen_vertex
        self.parent = parent
        self.children = []
        self.visits = 0
        self.value = 0.0

class MCTS:
    def __init__(self, iterations=100):
        self.iterations = iterations

    def select(self, node):
        while node.children:
            node = max(node.children, key=self.uct)
        return node

    def expand(self, node, possible_vertices):
        """Expand root node once by creating a child for each candidate action."""
        for v in possible_vertices:
            child = MCTSNode(v, node)
            node.children.append(child)

    def simulate(self, node, board, vertex_built):
        sim_board = catanBoard.from_initial_state(board)
        g = trainingHeadless(sim_board, node.chosen_vertex, vertex_built)
        res = g.play()
        return res["vp"]     
    def backpropagate(self, node, reward):
        node.value+=reward
        node.visits+=1
        node.parent.visits+=1

    def uct(self, node, c=1.0):
        if node.visits == 0:
            return float('inf')
        return node.value / node.visits + c * math.sqrt(math.log(node.parent.visits) / node.visits)

    def search(self, board, possible_vertices, vertex_built):
        """Flat MCTS: expand root once, then repeatedly simulate from children."""
        root = MCTSNode(chosen_vertex=None)
    
     # Expand root node once
        self.expand(root, possible_vertices)

        for _ in range(self.iterations):
         # Select a child using UCT (root's children only)
            node = max(root.children, key=self.uct)

            # Simulate full game from this child
            reward = self.simulate(node, board, vertex_built)

            # Backpropagate reward to root and child
            self.backpropagate(node, reward)

        # Return the action of the child with highest average value
        best_child = max(
            root.children,
            key=lambda n: n.value / n.visits if n.visits else float('-inf')
        )
        return best_child.chosen_vertex
def run_mcts_for_setup(sim_board, possible_vertices, vertex_built, sims=500, C=1.0, verbose=False):
    """
    Wrapper function to run MCTS for initial placement.
    """
    mcts = MCTS(iterations=sims)
    best_vertex = mcts.search(
        board=sim_board,
        possible_vertices=possible_vertices,
        vertex_built=vertex_built
    )
    return best_vertex
