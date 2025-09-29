#Settlers of Catan
#Heuristic AI class implementation

from board import *
from player import *
import numpy as np
import random
import copy
from mcts_setup import run_mcts_for_setup


#Class definition for an AI player
class heuristicAIPlayer(player):
    
    #Update AI player flag and resources
    def updateAI(self): 
        self.isAI = True
        self.setupResources = [] #List to keep track of setup resources
        self.resources = {'ORE':0, 'BRICK':4, 'WHEAT':2, 'WOOD':4, 'SHEEP':2} # set like this for initial setup
        self.setup_strategy = getattr(self, "setup_strategy", "default")
        print("Added new AI Player:", self.name)



    def initial_setup(self, board, strategy=None):
        possibleVertices = board.get_setup_settlements(self)

        if not possibleVertices:
            return
        
        strat = strategy or getattr(self, "setup_strategy", "default").lower()
        
        diceRoll_expectation = {2:1, 3:2, 4:3, 5:4, 6:5, 8:5, 9:4, 10:3, 11:2, 12:1, None:0}

        features = {}


        resources = {0: "WOOD", 1:"BRICK", 2:"WHEAT", 3:"SHEEP", 4:"ORE"}
        buildings = {"road":[1,1,0,0,0], "settlement":[1,1,1,1,0], "city":[0,0,2,0,3], "card":[0,0,1,1,1]}

        def building_speed(wood, brick, wheat, sheep, ore):
            speed = 0
            for b in buildings.values():
                speed+=max(b[0]*wood, b[1]*brick, b[2]*wheat, b[3]*sheep, b[4]*ore)
            return speed


        for v in possibleVertices.keys():
            prob_sum = 0
            res_set = set()
            wood_prob =brick_prob = wheat_prob= ore_prob= sheep_prob=0
            wood_freq = 1/(wheat_prob or float("inf"))
            brick_freq = 1/(brick_prob or float("inf"))
            ore_freq = 1/(ore_prob or float("inf"))
            sheep_freq = 1/(sheep_prob or float("inf"))
            wheat_freq = 1/(wheat_prob or float("inf"))
            for adj_hex in board.boardGraph[v].adjacentHexList:
                rtype = board.hexTileDict[adj_hex].resource.type
                num = board.hexTileDict[adj_hex].resource.num
                if rtype != "DESERT":
                    res_set.add(rtype)
                    prob = diceRoll_expectation[num]/36
                
                    if rtype== "WOOD":
                        wood_prob += prob
                    if rtype== "WHEAT":
                        wheat_prob+=prob
                    if rtype== "BRICK":
                        brick_prob+=prob
                    if rtype== "ORE":
                        ore_prob+=prob
                    if rtype== "SHEEP":
                        sheep_prob+=prob
                
                prob_sum += diceRoll_expectation[num]
            new_res_count = sum(1 for r in res_set if r not in getattr(self, "setupResources", []))
            has_wheat = ("WHEAT" in res_set)
            features[v] = {
                "prob_sum": prob_sum,
                "diversity": len(res_set),
                "new_res_count": new_res_count,
                "has_wheat": has_wheat,
                "res_set": res_set,
                "wheat_freq":wheat_freq,
                "brick_freq":brick_freq,
                "ore_freq":ore_freq,
                "sheep_freq":sheep_freq,
                "wood_freq":wood_freq,
                "building_speed": building_speed(wood_freq, brick_freq,wheat_freq, sheep_freq,ore_freq)
            }
        

        def score_default(f):
            # prob + 2*diversity + 2.5*new_res_count
            return f["prob_sum"] + 2*f["diversity"] + 2.5*f["new_res_count"]
        
        def score_production(f):
            # pure production, diversity tiebreak
            return f["prob_sum"] + 0.1*f["diversity"]
        
        def score_diveristy(f):
            # heavy diversity, some production, value new resources
            return 3*f["diversity"] + 0.5*f["prob_sum"] + 2*f["new_res_count"]
        
        def score_wheat(f):
            # wheat bonus, then production
            return (4 if f["has_wheat"] else 0) + 1*f["prob_sum"] + 2*f["new_res_count"] + 0.5*f["diversity"]
        
        def score_jsettlers(f):
            return -1*f["building_speed"]
        
        def score_best(f):
            return (2.77*f["prob_sum"] + 1.66*(f["diversity"] + 1.0*f["new_res_count"] + 1*f["has_wheat"]))
    

        scorers = {
            "default": score_default,
            "production": score_production,
            "diversity": score_diveristy,
            "wheat": score_wheat,
            "speed": score_jsettlers,
            "best_w": score_best,
        }
        if strat == "random":
            verts = list(possibleVertices.keys())
            if verts:
                vertexToBuild = verts[np.random.randint(0, len(verts))]
        elif strat == "mcts":
            print(f"MCTS for {self.name}: buildGraph['SETTLEMENTS'] = {self.buildGraph['SETTLEMENTS']}")
            vertex_built = self.buildGraph["SETTLEMENTS"][-1] if self.buildGraph["SETTLEMENTS"] else None
            print(f"vertex_built = {vertex_built}")
            vertexToBuild = run_mcts_for_setup(board, possibleVertices, vertex_built)
            
        else:
            scorer = scorers.get(strat, score_default)
            best_v, best_s = None, None
            for v, f in features.items():
                s = scorer(f)
                if best_s is None or s > best_s:
                    best_v, best_s = v, s
            vertexToBuild = best_v
        
        for adjacentHex in board.boardGraph[vertexToBuild].adjacentHexList:
            resourceType = board.hexTileDict[adjacentHex].resource.type
            if (resourceType not in self.setupResources and resourceType != "DESERT"):
                self.setupResources.append(resourceType)
        
        self.build_settlement(vertexToBuild, board)
        possibleRoads = board.get_setup_roads(self)
        if possibleRoads:
            edges = list(possibleRoads.keys())
            if edges:
                idx = np.random.randint(0, len(edges))
                a, b = edges[idx]
                self.build_road(a, b, board)


    def move(self, board):
        print("AI Player {} playing...".format(self.name))
        #Trade resources if there are excessive amounts of a particular resource
        self.trade()
        #Build a settlements, city and few roads
        possibleVertices = board.get_potential_settlements(self)
        if(possibleVertices != {} and (self.resources['BRICK'] > 0 and self.resources['WOOD'] > 0 and self.resources['SHEEP'] > 0 and self.resources['WHEAT'] > 0)):
            randomVertex = np.random.randint(0, len(possibleVertices.keys()))
            self.build_settlement(list(possibleVertices.keys())[randomVertex], board)

        #Build a City
        possibleVertices = board.get_potential_cities(self)
        if(possibleVertices != {} and (self.resources['WHEAT'] >= 2 and self.resources['ORE'] >= 3)):
            randomVertex = np.random.randint(0, len(possibleVertices.keys()))
            self.build_city(list(possibleVertices.keys())[randomVertex], board)

        #Build a couple roads
        for i in range(2):
            if(self.resources['BRICK'] > 0 and self.resources['WOOD'] > 0):
                possibleRoads = board.get_potential_roads(self)
                if possibleRoads:    
                    randomEdge = np.random.randint(0, len(possibleRoads.keys()))
                    self.build_road(list(possibleRoads.keys())[randomEdge][0], list(possibleRoads.keys())[randomEdge][1], board)

        #Draw a Dev Card with 1/3 probability
        devCardNum = np.random.randint(0, 3)
        if(devCardNum == 0):
            self.draw_devCard(board)
        
        return

    #Wrapper function to control all trading
    def trade(self):
        for r1, r1_amount in self.resources.items():
            if(r1_amount >= 6): #heuristic to trade if a player has more than 5 of a particular resource
                for r2, r2_amount in self.resources.items():
                    if(r2_amount < 1):
                        self.trade_with_bank(r1, r2)
                        break

    
    #Choose which player to rob
    def choose_player_to_rob(self, board):
        '''Heuristic function to choose the player with maximum points.
        Choose hex with maximum other players, Avoid blocking own resource
        args: game board object
        returns: hex index and player to rob
        '''
        #Get list of robber spots
        robberHexDict = board.get_robber_spots()
        maxHexScore = float("-inf")
        best_hex = None
        best_player = None

        for hex_ind, hexTile in robberHexDict.items():
            #Extract all 6 vertices of this hexTile
            vertexList = polygon_corners(board.flat, hexTile.hex)

            hexScore = 0 #Heuristic score for hexTile
            playerToRob_VP = -1
            candidate = None
            for vertex in vertexList:
                playerAtVertex = board.boardGraph[vertex].state['Player']
                if playerAtVertex == self:
                    hexScore -= self.victoryPoints
                elif playerAtVertex != None:
                    if sum(playerAtVertex.resources.values()) > 0:
                        hexScore += playerAtVertex.visibleVictoryPoints
                        if playerAtVertex.visibleVictoryPoints >= playerToRob_VP:
                            playerToRob_VP = playerAtVertex.visibleVictoryPoints
                            candidate = playerAtVertex
            if candidate is not None and hexScore >= maxHexScore:
                maxHexScore = hexScore
                best_hex = hex_ind
                best_player = candidate
            
        if best_hex is not None:
            return best_hex, best_player
        
        candidates = []
        for hex_ind, hexTile in robberHexDict.items():
            vertexList = polygon_corners(board.flat, hexTile.hex)
            seen = set()
            for vertex in vertexList:
                p = board.boardGraph[vertex].state["Player"]
                if p is not None and p is not self and p not in seen and sum(p.resources.values()) > 0:
                    candidates.append((hex_ind, p))
                    seen.add(p)
        if candidates:
            return random.choice(candidates)
        
        last_chance = []
        for hex_ind, hexTile in robberHexDict.items():
            vertexList = polygon_corners(board.flat, hexTile.hex)
            for vertex in vertexList:
                p = board.boardGraph[vertex].state["Player"]
                if p is not None and p is not self:
                    last_chance.append((hex_ind, p))
        if last_chance:
            return random.choice(last_chance)
        
        any_hex = next(iter(robberHexDict.keys()), None)
        return any_hex, None

    def heuristic_move_robber(self, board):
        '''Function to control heuristic AI robber
        Calls the choose_player_to_rob and move_robber functions
        args: board object
        '''
        #Get the best hex and player to rob
        hex_i, playerRobbed = self.choose_player_to_rob(board)
        if hex_i is None:
            return
        #Move the robber
        self.move_robber(hex_i, board, playerRobbed)

        return


    # def heuristic_play_dev_card(self, board):
    #     '''Heuristic strategies to choose and play a dev card
    #     args: board object
    #     '''
    #     #Check if player can play a devCard this turn
    #     if self.devCardPlayedThisTurn != True:
    #         #Get a list of all the unique dev cards this player can play
    #         devCardsAvailable = []
    #         for cardName, cardAmount in self.devCards.items():
    #             if(cardName != 'VP' and cardAmount >= 1): #Exclude Victory points
    #                 devCardsAvailable.append((cardName, cardAmount))

    #         if(len(devCardsAvailable) >=1):
                #If a hexTile is currently blocked, try and play a Knight

                #If expansion needed, try road-builder

                #If resources needed, try monopoly or year of plenty


    def resources_needed_for_settlement(self):
        '''Function to return the resources needed for a settlement
        args: player object - use self.resources
        returns: list of resources needed for a settlement
        '''
        resourcesNeededDict = {}
        for resourceName in self.resources.keys():
            if resourceName != 'ORE' and self.resources[resourceName] == 0:
                resourcesNeededDict[resourceName] = 1

        return resourcesNeededDict


    def resources_needed_for_city(self):
        '''Function to return the resources needed for a city
        args: player object - use self.resources
        returns: list of resources needed for a city
        '''
        resourcesNeededDict = {}
        if self.resources['ORE'] < 3:
            resourcesNeededDict['ORE'] = 3 - self.resources['ORE']

        if self.resources['WHEAT'] < 2:
            resourcesNeededDict['WHEAT'] = 2 - self.resources['WHEAT']

        return resourcesNeededDict

    def heuristic_discard(self):
        '''Function for the AI to choose a set of cards to discard upon rolling a 7
        '''
        return

    #Function to propose a trade -> give r1 and get r2
    #Propose a trade as a dictionary with {r1:amt_1, r2: amt_2} specifying the trade
    #def propose_trade_with_players(self):
    

    #Function to accept/reject trade - return True if accept
    #def accept_trade(self, r1_dict, r2_dict):
        

    #Function to find best action - based on gamestate
    def get_action(self):
        return

    #Function to execute the player's action
    def execute_action(self):
        return




