from ascii import from_ascii
from pal import *
IRIS_H=[
".....oooooo.....",
"...ookkkhhhoo...",
"..okkhhHHhhhho..",
".okkhhhhhhhhhhko",
".okhhhhhhhhkkLLo",
".okhhhhhhhkSLLLo",
".okhhhhhhkSooLLo",
".okhhhhhkSLSoowo",
".okhhhsSSSSLwweo",
"..okhssSSSSSSLLLo",
"..okgssSSSSSsLoo.",
"...oksSSSSSSmmo..",
"....ossSSSSSSSo..",
".....ossSSSSoo...",
".......osSSSo....",
".......ossSSo....",
]
IRIS_KEY={'o':OUT,'k':HAIR_I[0],'h':HAIR_I[1],'H':HAIR_I[2],'s':SK_I[0],'S':SK_I[1],'L':SK_I[2],'w':(236,226,214),'e':(10,6,8),'m':(110,40,40),'g':GOLD[2]}
BREU_H=[
"......oooooo......",
"....ooSSSLLLoo....",
"...oSSSSSLLLLLo...",
"..osSSSSSSSSLLLo..",
".osSSSSSSSSSSLLLo.",
".ossSSSSSSSSSSSLo.",
".ossSSSSSSSSbbbSLo",
".osssSSSSSbooooSLo",
".osssssSSSSSwweSSo",
".ossgsSSSSSSSSSSLLo",
".osssssSSSSSSSssLo.",
".ossssSSSSSWWWWWSo.",
"..osssSSSSWommmWSo.",
"..ossssSSSWWWWWSo..",
"...osssSSSSWWWWo...",
"....ossssSSWWWo....",
"....osssssSoWo.....",
"....ossssSSSo......",
]
BREU_KEY={'o':OUT,'s':SK_B[0],'S':SK_B[1],'L':SK_B[2],'W':WHITE[2],'b':WHITE[0],'w':(236,226,214),'e':(10,6,8),'m':(30,12,14),'g':GOLD[2]}
def iris_head(): return from_ascii(IRIS_H,IRIS_KEY)
def breu_head(): return from_ascii(BREU_H,BREU_KEY)
