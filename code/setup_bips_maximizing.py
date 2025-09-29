#import random
#import networkx


# for desert_index in range(0,19):
# adjust desert_index
desert_index = 9

board = [5,2,6,3,8,10,9,12,11,4,8,10,9,4,5,6,3,11]
new_board = board.copy()
new_board.insert(desert_index, 7) 
print(new_board)


corresponding_bips = []
for i in new_board:
    if i == 7:
        corresponding_bips.append(0)
    elif i < 7:
        corresponding_bips.append(i - 1)
    else:
        corresponding_bips.append(i*(-1) + 13)


vertices = {
    "a": [corresponding_bips[0] + corresponding_bips[12] + corresponding_bips[11], "r", "b", "aa"],
    "b": [corresponding_bips[0] + corresponding_bips[1] + corresponding_bips[12], "a", "c", "bb"],
    "c": [corresponding_bips[1] + corresponding_bips[12] + corresponding_bips[13], "b", "d", "t"], 
    "d": [corresponding_bips[1] + corresponding_bips[2] + corresponding_bips[13], "c", "e", "cc"],
    "e": [corresponding_bips[2] + corresponding_bips[3] + corresponding_bips[13], "d", "f", "dd"],
    "f": [corresponding_bips[3] + corresponding_bips[13] + corresponding_bips[14], "e", "g", "u"],
    "g": [corresponding_bips[3] + corresponding_bips[4] + corresponding_bips[14], "f", "h", "ee"],
    "h": [corresponding_bips[4] + corresponding_bips[5] + corresponding_bips[14], "g", "i", "ff"],
    "i": [corresponding_bips[4] + corresponding_bips[5] + corresponding_bips[14], "h", "j", "v"],
    "j": [corresponding_bips[5] + corresponding_bips[6] + corresponding_bips[15], "i", "k", "gg"],
    "k": [corresponding_bips[6] + corresponding_bips[7] + corresponding_bips[15], "j", "l", "hh"],
    "l": [corresponding_bips[7] +corresponding_bips[15] + corresponding_bips[16], "k", "m", "w"],
    "m": [corresponding_bips[7] + corresponding_bips[8] + corresponding_bips[16], "l", "n", "ii"],
    "n": [corresponding_bips[8] + corresponding_bips[9] + corresponding_bips[16], "m", "o", "jj"],
    "o": [corresponding_bips[9] + corresponding_bips[16] + corresponding_bips[17], "n", "p", "x"],
    "p": [corresponding_bips[9] + corresponding_bips[10] + corresponding_bips[17], "o", "q", "kk"],
    "q": [corresponding_bips[10] + corresponding_bips[11] + corresponding_bips[17], "p", "r", "ll"],
    "r": [corresponding_bips[11] + corresponding_bips[12] + corresponding_bips[17], "q", "a", "s"],
    "s": [corresponding_bips[12] + corresponding_bips[17] + corresponding_bips[18], "r", "t", "x"],
    "t": [corresponding_bips[12] + corresponding_bips[13] + corresponding_bips[18], "c", "s", "u"],
    "u": [corresponding_bips[13] + corresponding_bips[14] + corresponding_bips[18], "t", "f", "v"],
    "v": [corresponding_bips[14] + corresponding_bips[15] + corresponding_bips[18], "u", "w", "i"],
    "w": [corresponding_bips[15] + corresponding_bips[16] + corresponding_bips[18], "v", "x", "l"],
    "x": [corresponding_bips[16] + corresponding_bips[17] + corresponding_bips[18], "w", "s", "o"],
    "aa": [corresponding_bips[0] + corresponding_bips[11], "a"],
    "bb": [corresponding_bips[0] + corresponding_bips[1], "b"],
    "cc": [corresponding_bips[1] + corresponding_bips[2], "d"],
    "dd": [corresponding_bips[2] + corresponding_bips[3], "e"],
    "ee": [corresponding_bips[3] + corresponding_bips[4], "g"],
    "ff": [corresponding_bips[4] +corresponding_bips[5], "h"],
    "gg": [corresponding_bips[5] + corresponding_bips[6], "j"],
    "hh": [corresponding_bips[6] + corresponding_bips[7], "k"],
    "ii": [corresponding_bips[7] + corresponding_bips[8], "m"],
    "jj": [corresponding_bips[8] + corresponding_bips[9], "n"],
    "kk": [corresponding_bips[9] + corresponding_bips[10], "p"],
    "ll": [corresponding_bips[10] + corresponding_bips[11], "q"]

}



# creating an array with the sum of the bips for the neighbors

neighbor_pips = {}

for x in vertices:
    sum = 0 
    for i in vertices[x][1:]:
        sum = sum + vertices[i][0]

    neighbor_pips[x] = sum

#print(neighbor_pips)


# algorithm for choosing the settlements. first priority is highest bips, second is the one with the highest neighbor_pips
result = []

count = 0
while (count < 8):

    max_value = max(v[0] for v in vertices.values()) 
    keys_with_max = [k for k, v in vertices.items() if v[0]==max_value]

    #this gives me the key within the keys_with_max that has the highest neighbor_pips value (it is a vertex)
    settle_vertex = max(keys_with_max, key=lambda k: neighbor_pips[k])

    result.append(max_value)

    #remove the vertices that the settle vertex touches
    for i in vertices[settle_vertex][1:]:
        del vertices[i]
        #remove from the vertices.values() the vertices that were just removed  
        for v in vertices.values():
            v[1:] = [x for x in v[1:] if x != i]

    del vertices[settle_vertex]


    count += 1


sum = []

i = 0
j = 7
while (i < 4):
    sum.append(result[i] + result[j])
    i += 1
    j -= 1

print(sum)








#print(max_value)
#print(keys_with_max)
#print(settle_vertex)

#print(vertices)






