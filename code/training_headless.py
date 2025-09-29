from board import catanBoard
from player import *
from simulationPlayer import simulationPlayer
import numpy as np
import queue
import random
import csv
import time
import copy

class trainingHeadless:
    def __init__(self, board, chosen_vertex, vertex_built, max_points: int = 10, seed: int | None = None, strategies=None, weights_map=None):
        self.board = board
        self.maxPoints = max_points
        self.numPlayers = 4
        self.gameOver = False
        self.player_of_interest = None
        self.vertex_built = vertex_built
        self.chosen_vertex= chosen_vertex
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed % (2**32 - 1))

        self.diceStats = {k: 0 for k in range(2, 13)}
        self.diceStats_list = []

        self.playerQueue = queue.Queue(self.numPlayers)

        self.strategies = strategies or ["default"]*self.numPlayers
        self.weights_map = weights_map or {}

        self.last_progress_turn = 0
        self.last_vp_snapshot = [0]*self.numPlayers
    

        self._init_players()
        self._initial_setup()

    def _init_players(self):
        colors = ['black', 'darkslateblue', 'magenta4', 'orange1']
        for i in range(self.numPlayers):
            name = f"player{i+1}"
            p = simulationPlayer(name, colors[i])
            p.updateAI()
            p.setup_strategy = self.strategies[i]
            p.live_game=self

            if i in self.weights_map:
                w = self.weights_map[i]
                p.setup_weights = {
                    "prob_sum": float(w.get("prob_sum", 0.0)),
                    "diversity": float(w.get("diversity", 0.0)),
                    "new_res_count": float(w.get("new_res_count", 0.0)),
                    "has_wheat": float(w.get("has_wheat", 0.0))
                }
            self.playerQueue.put(p)
    
    def _initial_setup(self):
        plist = list(self.playerQueue.queue)     
        num_settlements = sum(1 for v in self.board.boardGraph.values() if v.isColonised)

        print(f"DEBUG: num_settlements = {num_settlements}")
        print(f"DEBUG: len(plist) = {len(plist)}")

        if num_settlements < 4:
            self.player_of_interest = plist[num_settlements % 4]
            i = 0
            # Need to use items() here too to get coordinates
            for v_coord, v in self.board.boardGraph.items():  # Changed from .values()
                if v.isColonised:
                    self.board.boardGraph[v_coord].state['Player'] = plist[i]  # Use v_coord
                    plist[i].buildGraph['SETTLEMENTS'].append(v_coord)  # Use v_coord
                    if v.port and v.port not in plist[i].portList:
                        plist[i].portList.append(v.port)
                    i += 1
        
            self.player_of_interest.build_settlement(self.chosen_vertex, self.board)
            new_num_settlements = num_settlements + 1
            # forward placement
            for p in plist[new_num_settlements % 4:]:
                p.initial_setup(self.board)
            
            for p in reversed(plist):
                p.initial_setup(self.board)
                last_settlement = p.buildGraph['SETTLEMENTS'][-1]
                for hex_id in self.board.boardGraph[last_settlement].adjacentHexList:
                    r = self.board.hexTileDict[hex_id].resource.type
                    if r != 'DESERT':
                        p.resources[r] += 1

        if(num_settlements>=4):
            ##Assign placed vertex to the player of interest
            self.player_of_interest = plist[7- num_settlements]
            self.board.boardGraph[self.vertex_built].state['Player']=self.player_of_interest
            self.player_of_interest.buildGraph['SETTLEMENTS'].append(self.vertex_built)
            if((self.board.boardGraph[self.vertex_built].port != False) and (self.board.boardGraph[self.vertex_built].port not in self.player_of_interest.portList)):
                self.player_of_interest.portList.append(self.board.boardGraph[self.vertex_built].port)
            
            placement_order = [0, 1, 2, 3, 3, 2, 1, 0]
            idx = 0
            #assign to other players
            for v_coord, v in self.board.boardGraph.items():  # Use items() to get both
                if v.isColonised and v_coord != self.vertex_built:  # Compare coordinates
                     player = plist[placement_order[idx]]
                     if player == self.player_of_interest:
                        idx += 1
                        continue
        
                     v.state['Player'] = player
                     player.buildGraph['SETTLEMENTS'].append(v_coord)  # Store coordinate, not v
                     
                     #Give players ze resources
                     if len(player.buildGraph['SETTLEMENTS'])>1:
                            last_settlement = player.buildGraph['SETTLEMENTS'][-1]
                            for hex_id in self.board.boardGraph[last_settlement].adjacentHexList:
                                r = self.board.hexTileDict[hex_id].resource.type
                                if r != 'DESERT':
                                    player.resources[r] += 1
        
                     if v.port and v.port not in player.portList:
                         player.portList.append(v.port)
        
                     idx += 1
                  

            self.player_of_interest.build_settlement(self.chosen_vertex, self.board)
            num_settlements+=1
            # reverse placement + starting resources
            for p in reversed(plist[:8-num_settlements]):
                p.initial_setup(self.board)
                last_settlement = p.buildGraph['SETTLEMENTS'][-1]
                for hex_id in self.board.boardGraph[last_settlement].adjacentHexList:
                    r = self.board.hexTileDict[hex_id].resource.type
                    if r != 'DESERT':
                        p.resources[r] += 1

    @staticmethod
    def _roll2d6():
        d1 = np.random.randint(1, 7)
        d2 = np.random.randint(1, 7)
        return d1 + d2

    def _distribute_resources(self, diceRoll: int, currentPlayer):
        if diceRoll == 7:
            # robber heuristic owned by players
            currentPlayer.heuristic_move_robber(self.board)
            return

        hexes = self.board.getHexResourceRolled(diceRoll)
        for p in list(self.playerQueue.queue):
            # settlements
            for v in p.buildGraph['SETTLEMENTS']:
                for h in self.board.boardGraph[v].adjacentHexList:
                    if h in hexes and self.board.hexTileDict[h].robber is False:
                        r = self.board.hexTileDict[h].resource.type
                        p.resources[r] += 1
            # cities
            for v in p.buildGraph['CITIES']:
                for h in self.board.boardGraph[v].adjacentHexList:
                    if h in hexes and self.board.hexTileDict[h].robber is False:
                        r = self.board.hexTileDict[h].resource.type
                        p.resources[r] += 2

    def _check_longest_road(self, p):
        if p.maxRoadLength < 5:
            return
        longest = True
        for q in list(self.playerQueue.queue):
            if q is not p and q.maxRoadLength >= p.maxRoadLength:
                longest = False
                break
        if longest and not p.longestRoadFlag:
            # take it from previous holder if any
            for q in list(self.playerQueue.queue):
                if q.longestRoadFlag:
                    q.longestRoadFlag = False
                    q.victoryPoints -= 2
                    break
            p.longestRoadFlag = True
            p.victoryPoints += 2

    def _check_largest_army(self, p):
        if p.knightsPlayed < 3:
            return
        largest = True
        for q in list(self.playerQueue.queue):
            if q is not p and q.knightsPlayed >= p.knightsPlayed:
                largest = False
                break
        if largest and not p.largestArmyFlag:
            for q in list(self.playerQueue.queue):
                if q.largestArmyFlag:
                    q.largestArmyFlag = False
                    q.victoryPoints -= 2
                    break
            p.largestArmyFlag = True
            p.victoryPoints += 2

    # ---- PLAY ONE GAME HEADLESS ----
    def play(self):
        """
        Runs a complete headless game.
        Returns:
            dict with winner name, turns, dice stats, and per-player VPs.
        """
        numTurns = 0
        while not self.gameOver:
            for curr in list(self.playerQueue.queue):
                numTurns += 1

                # turn upkeep
                curr.updateDevCards()
                curr.devCardPlayedThisTurn = False

                # dice & resources
                roll = self._roll2d6()
                self.diceStats[roll] += 1
                self.diceStats_list.append(roll)
                self._distribute_resources(roll, curr)

                # AI takes actions (build/trade/dev/robber decisions are internal)
                curr.move(self.board)

                # meta checks
                self._check_longest_road(curr)
                self._check_largest_army(curr)

                # win?
                if curr.victoryPoints >= self.maxPoints:
                    self.gameOver = True
                    winner = curr.name
                    turns = int(numTurns / self.numPlayers)
                    # assemble results
                    res = {
                        "winner": winner,
                        "turns": turns,
                        "dice_stats": dict(self.diceStats),
                        "vp":self.player_of_interest.victoryPoints
                    }
                    # attach per-player VPs
                    for p in list(self.playerQueue.queue):
                        res[f"{p.name}_vp"] = p.victoryPoints
                    return res

                current_vps = [p.victoryPoints for p in list(self.playerQueue.queue)]
                if current_vps != self.last_vp_snapshot:
                    self.last_progress_turn = numTurns
                    self.last_vp_snapshot = current_vps

                turns_since_progress = int(numTurns / self.numPlayers) - int(self.last_progress_turn / self.numPlayers)
                if turns_since_progress >= 10:
                    self.gameOver = True
                    return {
                        "winner": None,
                        "turns": int(numTurns / self.numPlayers),
                        "dice_stats": dict(self.diceStats),
                        "vp": self.player_of_interest.victoryPoints
                    }
                    for p in list(self.playerQueue.queue):
                        res[f"{p.name}_vp"] = p.victoryPoints
                    return res
        # fallback (shouldn’t reach here)
        return {"winner": None, "turns": None, "dice_stats": dict(self.diceStats)}

# ---- Convenience: run a batch and write CSV ----
def run_series(n_games=10, csv_path="results_headless.csv", master_seed=None, log_every=1, strategies=None):
    if master_seed is not None:
        random.seed(master_seed)
        np.random.seed(master_seed % (2**32 - 1))

    header = ["timestamp", "game_index", "winner", "turns"]
    wrote_header = False

    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        # Will expand columns dynamically once we see first game's players
        for i in range(1, n_games + 1):
            g = catanAIGameHeadless(strategies=strategies)
            res = g.play()

            # extend header with per-player VP columns on first result
            extra_keys = [k for k in res.keys() if k not in ("winner", "turns", "dice_stats")]
            if not wrote_header:
                w.fieldnames = header + extra_keys
                w.writeheader()
                wrote_header = True

            row = {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "game_index": i,
                "winner": res.get("winner"),
                "turns": res.get("turns"),
            }
            for k in extra_keys:
                row[k] = res.get(k)
            w.writerow(row)

            if log_every and i % log_every == 0:
                print(f"[{i}/{n_games}] winner={res.get('winner')} turns={res.get('turns')}")

    print(f"Saved {n_games} games to {csv_path}")
