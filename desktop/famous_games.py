"""
Curated set of famous historical chess games / checkmate patterns,
used by the Learn / Trainer mode. Move lists are SAN (Standard
Algebraic Notation), ply-by-ply (alternating White, Black), verified
against multiple independent sources (Wikipedia, chessgames.com,
chesshistory.com) before being included here.

difficulty: 1 (easiest / shortest) .. 5 (hardest / longest)
"""

FAMOUS_GAMES = [
    {
        "id": "fools_mate",
        "name": "Fool's Mate",
        "white": "Theoretical",
        "black": "Theoretical",
        "year": "-",
        "difficulty": 1,
        "info": "The fastest possible checkmate in chess: only 2 moves. "
                "A cautionary tale about weakening your own king too early.",
        "moves": ["f3", "e5", "g4", "Qh4#"],
    },
    {
        "id": "scholars_mate",
        "name": "Scholar's Mate",
        "white": "Theoretical",
        "black": "Theoretical",
        "year": "-",
        "difficulty": 1,
        "info": "The classic 4-move beginner's trap: Queen and bishop team up "
                "on f7 before Black can finish developing.",
        "moves": ["e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6", "Qxf7#"],
    },
    {
        "id": "legals_mate",
        "name": "Legal's Mate",
        "white": "Kermur Sire de Legal",
        "black": "Saint Brie",
        "year": "1750",
        "difficulty": 2,
        "info": "White 'sacrifices' the queen on move 5, then mates with "
                "two knights and a bishop. The oldest named mating trap in chess.",
        "moves": [
            "e4", "e5", "Nf3", "d6", "Bc4", "Bg4", "Nc3", "g6",
            "Nxe5", "Bxd1", "Bxf7+", "Ke7", "Nd5#",
        ],
    },
    {
        "id": "opera_game",
        "name": "The Opera Game",
        "white": "Paul Morphy",
        "black": "Duke Karl / Count Isouard",
        "year": "1858",
        "difficulty": 3,
        "info": "Played during an opera performance in Paris. A masterclass "
                "in rapid development, ending in a queen sacrifice and a "
                "quiet rook checkmate.",
        "moves": [
            "e4", "e5", "Nf3", "d6", "d4", "Bg4", "dxe5", "Bxf3",
            "Qxf3", "dxe5", "Bc4", "Nf6", "Qb3", "Qe7", "Nc3", "c6",
            "Bg5", "b5", "Nxb5", "cxb5", "Bxb5+", "Nbd7", "O-O-O", "Rd8",
            "Rxd7", "Rxd7", "Rd1", "Qe6", "Bxd7+", "Nxd7", "Qb8+", "Nxb8",
            "Rd8#",
        ],
    },
    {
        "id": "adams_torre",
        "name": "The Back-Rank Combination",
        "white": "Edwin Z. Adams",
        "black": "Carlos Torre",
        "year": "1920",
        "difficulty": 3,
        "info": "The most famous back-rank combination in chess literature: "
                "White offers his queen six times in a row to clear the way "
                "to Black's back rank.",
        "moves": [
            "e4", "e5", "Nf3", "d6", "d4", "exd4", "Qxd4", "Nc6",
            "Bb5", "Bd7", "Bxc6", "Bxc6", "Nc3", "Nf6", "O-O", "Be7",
            "Nd5", "Bxd5", "exd5", "O-O", "Bg5", "c6", "c4", "cxd5",
            "cxd5", "Re8", "Rfe1", "a5", "Re2", "Rc8", "Rae1", "Qd7",
            "Bxf6", "Bxf6", "Qg4", "Qb5", "Qc4", "Qd7", "Qc7", "Qb5",
            "a4", "Qxa4", "Re4", "Qb5", "Qxb7",
        ],
    },
    {
        "id": "immortal_game",
        "name": "The Immortal Game",
        "white": "Adolf Anderssen",
        "black": "Lionel Kieseritzky",
        "year": "1851",
        "difficulty": 4,
        "info": "Anderssen sacrifices a bishop, both rooks, and his queen, "
                "then delivers checkmate with just three minor pieces. The "
                "most famous attacking game of the Romantic era.",
        "moves": [
            "e4", "e5", "f4", "exf4", "Bc4", "Qh4+", "Kf1", "b5",
            "Bxb5", "Nf6", "Nf3", "Qh6", "d3", "Nh5", "Nh4", "Qg5",
            "Nf5", "c6", "g4", "Nf6", "Rg1", "cxb5", "h4", "Qg6",
            "h5", "Qg5", "Qf3", "Ng8", "Bxf4", "Qf6", "Nc3", "Bc5",
            "Nd5", "Qxb2", "Bd6", "Bxg1", "e5", "Qxa1+", "Ke2", "Na6",
            "Nxg7+", "Kd8", "Qf6+", "Nxf6", "Be7#",
        ],
    },
    {
        "id": "evergreen_game",
        "name": "The Evergreen Game",
        "white": "Adolf Anderssen",
        "black": "Jean Dufresne",
        "year": "1852",
        "difficulty": 4,
        "info": "Anderssen's other masterpiece: three sacrifices in one "
                "attacking combination, called 'an evergreen in the laurel "
                "crown' of the great champion.",
        "moves": [
            "e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "b4", "Bxb4",
            "c3", "Ba5", "d4", "exd4", "O-O", "d3", "Qb3", "Qf6",
            "e5", "Qg6", "Re1", "Nge7", "Ba3", "b5", "Qxb5", "Rb8",
            "Qa4", "Bb6", "Nbd2", "Bb7", "Ne4", "Qf5", "Bxd3", "Qh5",
            "Nf6+", "gxf6", "exf6", "Rg8", "Rad1", "Qxf3", "Rxe7+", "Nxe7",
            "Qxd7+", "Kxd7", "Bf5+", "Ke8", "Bd7+", "Kf8", "Bxe7#",
        ],
    },
    {
        "id": "game_of_century",
        "name": "The Game of the Century",
        "white": "Donald Byrne",
        "black": "Bobby Fischer",
        "year": "1956",
        "difficulty": 5,
        "info": "Played by 13-year-old Bobby Fischer. A stunning queen "
                "sacrifice on move 17 launches a king hunt that nets far "
                "more material than the queen was worth.",
        "moves": [
            "Nf3", "Nf6", "c4", "g6", "Nc3", "Bg7", "d4", "O-O",
            "Bf4", "d5", "Qb3", "dxc4", "Qxc4", "c6", "e4", "Nbd7",
            "Rd1", "Nb6", "Qc5", "Bg4", "Bg5", "Na4", "Qa3", "Nxc3",
            "bxc3", "Nxe4", "Bxe7", "Qb6", "Bc4", "Nxc3", "Bc5", "Rfe8+",
            "Kf1", "Be6", "Bxb6", "Bxc4+", "Kg1", "Ne2+", "Kf1", "Nxd4+",
            "Kg1", "Ne2+", "Kf1", "Nc3+", "Kg1", "axb6", "Qb4", "Ra4",
            "Qxb6", "Nxd1", "h3", "Rxa2", "Kh2", "Nxf2", "Re1", "Rxe1",
            "Qd8+", "Bf8", "Nxe1", "Bd5", "Nf3", "Ne4", "Qb8", "b5",
            "h4", "h5", "Ne5", "Kg7", "Kg1", "Bc5+", "Kf1", "Ng3+",
            "Ke1", "Bb4+", "Kd1", "Bb3+", "Kc1", "Ne2+", "Kb1", "Nc3+",
            "Kc1", "Rc2#",
        ],
    },
    {
        "id": "kasparov_immortal",
        "name": "Kasparov's Immortal",
        "white": "Garry Kasparov",
        "black": "Veselin Topalov",
        "year": "1999",
        "difficulty": 5,
        "info": "A modern immortal: Kasparov sacrifices an exchange and a "
                "rook, driving Topalov's king from one end of the board to "
                "the other before forcing resignation.",
        "moves": [
            "e4", "d6", "d4", "Nf6", "Nc3", "g6", "Be3", "Bg7",
            "Qd2", "c6", "f3", "b5", "Nge2", "Nbd7", "Bh6", "Bxh6",
            "Qxh6", "Bb7", "a3", "e5", "O-O-O", "Qe7", "Kb1", "a6",
            "Nc1", "O-O-O", "Nb3", "exd4", "Rxd4", "c5", "Rd1", "Nb6",
            "g3", "Kb8", "Na5", "Ba8", "Bh3", "d5", "Qf4+", "Ka7",
            "Rhe1", "d4", "Nd5", "Nbxd5", "exd5", "Qd6", "Rxd4", "cxd4",
            "Re7+", "Kb6", "Qxd4+", "Kxa5", "b4+", "Ka4", "Qc3", "Qxd5",
            "Ra7", "Bb7", "Rxb7", "Qc4", "Qxf6", "Kxa3", "Qxa6+", "Kxb4",
            "c3+", "Kxc3", "Qa1+", "Kd2", "Qb2+", "Kd1", "Bf1", "Rd2",
            "Rd7", "Rxd7", "Bxc4", "bxc4", "Qxh8", "Rd3", "Qa8", "c3",
            "Qa4+", "Ke1", "f4", "f5", "Kc1", "Rd2", "Qa7",
        ],
    },
    {
        "id": "reti_tartakower",
        "name": "Reti's Eleven-Move Mate",
        "white": "Richard Reti",
        "black": "Savielly Tartakower",
        "year": "1910",
        "difficulty": 2,
        "info": "Called the most famous miniature of the 20th century. Reti "
                "sacrifices his queen, then mates with a bishop using the "
                "power of a double check.",
        "moves": [
            "e4", "c6", "d4", "d5", "Nc3", "dxe4", "Nxe4", "Nf6",
            "Qd3", "e5", "dxe5", "Qa5+", "Bd2", "Qxe5", "O-O-O", "Nxe4",
            "Qd8+", "Kxd8", "Bg5+", "Kc7", "Bd8#",
        ],
    },
    {
        "id": "bodens_mate",
        "name": "Boden's Mate",
        "white": "R. Schulder",
        "black": "Samuel Boden",
        "year": "1853",
        "difficulty": 3,
        "info": "The game that gave the famous two-bishop mating pattern "
                "its name: Black sacrifices the queen to open both diagonals "
                "onto the white king.",
        "moves": [
            "e4", "e5", "Nf3", "d6", "c3", "f5", "Bc4", "Nf6",
            "d4", "fxe4", "dxe5", "exf3", "exf6", "Qxf6", "gxf3", "Nc6",
            "f4", "Bd7", "Be3", "O-O-O", "Nd2", "Re8", "Qf3", "Bf5",
            "O-O-O", "d5", "Bxd5", "Qxc3+", "bxc3", "Ba3#",
        ],
    },
    {
        "id": "rubinstein_immortal",
        "name": "Rubinstein's Immortal",
        "white": "Georg Rotlewi",
        "black": "Akiba Rubinstein",
        "year": 1907,
        "difficulty": 4,
        "info": ("One of the most famous combinations ever played. Rubinstein's queen and rook work "
                 "together to trap Rotlewi's king: after 22...Rxc3! and 23...Rd2!, White's queen is "
                 "overloaded and mate with ...Rxh2# can no longer be stopped. Rotlewi resigns rather "
                 "than watch it land on the board."),
        "moves": ["d4","d5","Nf3","e6","e3","c5","c4","Nc6","Nc3","Nf6","dxc5","Bxc5","a3","a6","b4","Bd6",
                  "Bb2","O-O","Qd2","Qe7","Bd3","dxc4","Bxc4","b5","Bd3","Rd8","Qe2","Bb7","O-O","Ne5",
                  "Nxe5","Bxe5","f4","Bc7","e4","Rac8","e5","Bb6+","Kh1","Ng4","Be4","Qh4","g3","Rxc3",
                  "gxh4","Rd2","Qxd2","Bxe4+","Qg2","Rh3"],
    },
    {
        "id": "steinitz_bardeleben",
        "name": "The Hastings Gem",
        "white": "Wilhelm Steinitz",
        "black": "Curt von Bardeleben",
        "year": 1895,
        "difficulty": 5,
        "info": ("Steinitz tears open the center with a rook sacrifice on e7, and von Bardeleben, "
                 "seeing the forced mate coming, simply got up and walked out of the tournament hall "
                 "without resigning. Steinitz then showed the watching crowd the full forced mate, "
                 "ending with the queen delivering checkmate on d6."),
        "moves": ["e4","e5","Nf3","Nc6","Bc4","Bc5","c3","Nf6","d4","exd4","cxd4","Bb4+","Nc3","d5","exd5","Nxd5",
                  "O-O","Be6","Bg5","Be7","Bxd5","Bxd5","Nxd5","Qxd5","Bxe7","Nxe7","Re1","f6","Qe2","Qd7","Rac1","c6",
                  "d5","cxd5","Nd4","Kf7","Ne6","Rhc8","Qg4","g6","Ng5+","Ke8","Rxe7+","Kf8","Rf7+","Kg8","Rg7+","Kh8",
                  "Rxh7+","Kg8","Rg7+","Kh8","Qh4+","Kxg7","Qh7+","Kf8","Qh8+","Ke7","Qg7+","Ke8","Qg8+","Ke7","Qf7+","Kd8",
                  "Qf8+","Qe8","Nf7+","Kd7","Qd6#"],
    },
    {
        "id": "short_timman",
        "name": "Short's King Walk",
        "white": "Nigel Short",
        "black": "Jan Timman",
        "year": 1991,
        "difficulty": 4,
        "info": ("One of the most famous images in chess: White's own king marches up the board in the "
                 "middlegame, from g1 all the way to g5, to join the attack in person. Short calmly walks "
                 "his king through the firing line because Black has no safe way to stop it. "
                 "Timman resigned, facing an unstoppable mate."),
        "moves": ["e4","Nf6","e5","Nd5","d4","d6","Nf3","g6","Bc4","Nb6","Bb3","Bg7","Qe2","Nc6","O-O","O-O",
                  "h3","a5","a4","dxe5","dxe5","Nd4","Nxd4","Qxd4","Re1","e6","Nd2","Nd5","Nf3","Qc5","Qe4","Qb4",
                  "Bc4","Nb6","b3","Nxc4","bxc4","Re8","Rd1","Qc5","Qh4","b6","Be3","Qc6","Bh6","Bh8","Rd8","Bb7",
                  "Rad1","Bg7","R8d7","Rf8","Bxg7","Kxg7","R1d4","Rae8","Qf6+","Kg8","h4","h5","Kh2","Rc8","Kg3","Rce8",
                  "Kf4","Bc8","Kg5"],
    },
    {
        "id": "lasker_bauer",
        "name": "The Double Bishop Sacrifice",
        "white": "Emanuel Lasker",
        "black": "Johann Bauer",
        "year": 1889,
        "difficulty": 4,
        "info": ("The game that introduced the world to the classic double bishop sacrifice on h7 and g7: "
                 "Lasker gives up both bishops one after another to drag Black's king into the open, then "
                 "wins the queen and mops up. The pattern became a textbook method for "
                 "attacking a castled king."),
        "moves": ["f4","d5","e3","Nf6","b3","e6","Bb2","Be7","Bd3","b6","Nc3","Bb7","Nf3","Nbd7","O-O","O-O",
                  "Ne2","c5","Ng3","Qc7","Ne5","Nxe5","Bxe5","Qc6","Qe2","a6","Nh5","Nxh5","Bxh7+","Kxh7","Qxh5+","Kg8",
                  "Bxg7","Kxg7","Qg4+","Kh7","Rf3","e5","Rh3+","Qh6","Rxh6+","Kxh6","Qd7","Bf6","Qxb7","Kg7","Rf1","Rab8",
                  "Qd7","Rfd8","Qg4+","Kf8","fxe5","Bg7","e6","Rb7","Qg6","f6","Rxf6+","Bxf6","Qxf6+","Ke8","Qh8+","Ke7",
                  "Qg7+","Kxe6","Qxb7","Rd6","Qxa6","d4","exd4","cxd4","h4","d3","Qxd3"],
    },
    {
        "id": "nezhmetdinov_immortal",
        "name": "Nezhmetdinov's Immortal",
        "white": "Lev Polugaevsky",
        "black": "Rashid Nezhmetdinov",
        "year": 1958,
        "difficulty": 5,
        "info": ("Often called the most beautiful game ever played. Nezhmetdinov sacrifices his queen "
                 "with 24...Rxf4! and chases the white king across the board with "
                 "quiet moves and checks until Polugaevsky resigned facing an unstoppable mating net."),
        "moves": ["d4","Nf6","c4","d6","Nc3","e5","e4","exd4","Qxd4","Nc6","Qd2","g6","b3","Bg7","Bb2","O-O",
                  "Bd3","Ng4","Nge2","Qh4","Ng3","Nge5","O-O","f5","f3","Bh6","Qd1","f4","Nge2","g5","Nd5","g4",
                  "g3","fxg3","hxg3","Qh3","f4","Be6","Bc2","Rf7","Kf2","Qh2+","Ke3","Bxd5","cxd5","Nb4","Rh1","Rxf4",
                  "Rxh2","Rf3+","Kd4","Bg7","a4","c5+","dxc6","bxc6","Bd3","Nexd3+","Kc4","d5+","exd5","cxd5+","Kb5","Rb8+",
                  "Ka5","Nc6+"],
    },
    {
        "id": "nezhmetdinov_chernikov",
        "name": "Nezhmetdinov's Queen Sacrifice",
        "white": "Rashid Nezhmetdinov",
        "black": "Oleg Chernikov",
        "year": 1962,
        "difficulty": 4,
        "info": ("Nezhmetdinov gives up his queen with 12.Qxf6! for little more than open lines and a lasting "
                 "initiative, then spends the rest of the game hunting down Black's king with his minor "
                 "pieces and rooks until Black's position collapsed."),
        "moves": ["e4","c5","Nf3","Nc6","d4","cxd4","Nxd4","g6","Nc3","Bg7","Be3","Nf6","Bc4","O-O","Bb3","Ng4",
                  "Qxg4","Nxd4","Qh4","Qa5","O-O","Bf6","Qxf6","Ne2+","Nxe2","exf6","Nc3","Re8","Nd5","Re6","Bd4","Kg7",
                  "Rad1","d6","Rd3","Bd7","Rf3","Bb5","Bc3","Qd8","Nxf6","Be2","Nxh7+","Kg8","Rh3","Re5","f4","Bxf1",
                  "Kxf1","Rc8","Bd4","b5","Ng5","Rc7","Bxf7+","Rxf7","Rh8+","Kxh8","Nxf7+","Kh7","Nxd8","Rxe4","Nc6","Rxf4+",
                  "Ke2"],
    },
    {
        "id": "levitsky_marshall",
        "name": "The Gold Coins Game",
        "white": "Stepan Levitsky",
        "black": "Frank Marshall",
        "year": 1912,
        "difficulty": 3,
        "info": ("Legend has it spectators showered the board with gold coins after Marshall's final "
                 "move, 23...Qg3!!, which lets White capture the queen in three "
                 "different ways, all of them losing. Levitsky resigned on the spot."),
        "moves": ["d4","e6","e4","d5","Nc3","c5","Nf3","Nc6","exd5","exd5","Be2","Nf6","O-O","Be7","Bg5","O-O",
                  "dxc5","Be6","Nd4","Bxc5","Nxe6","fxe6","Bg4","Qd6","Bh3","Rae8","Qd2","Bb4","Bxf6","Rxf6","Rad1","Qc5",
                  "Qe2","Bxc3","bxc3","Qxc3","Rxd5","Nd4","Qh5","Ref8","Re5","Rh6","Qg5","Rxh3","Rc5","Qg3"],
    },
    {
        "id": "bogoljubov_alekhine",
        "name": "The Three Queens Game",
        "white": "Efim Bogoljubov",
        "black": "Alexander Alekhine",
        "year": 1922,
        "difficulty": 5,
        "info": ("Alekhine ranked this among his two most brilliant games. He sacrifices his queen, then promotes a "
                 "pawn to a new queen, then sacrifices that one too, and later promotes "
                 "once more to reach a winning pawn ending."),
        "moves": ["d4","f5","c4","Nf6","g3","e6","Bg2","Bb4+","Bd2","Bxd2+","Nxd2","Nc6","Ngf3","O-O","O-O","d6",
                  "Qb3","Kh8","Qc3","e5","e3","a5","b3","Qe8","a3","Qh5","h4","Ng4","Ng5","Bd7","f3","Nf6",
                  "f4","e4","Rfd1","h6","Nh3","d5","Nf1","Ne7","a4","Nc6","Rd2","Nb4","Bh1","Qe8","Rg2","dxc4",
                  "bxc4","Bxa4","Nf2","Bd7","Nd2","b5","Nd1","Nd3","Rxa5","b4","Rxa8","bxc3","Rxe8","c2","Rxf8+","Kh7",
                  "Nf2","c1=Q+","Nf1","Ne1","Rh2","Qxc4","Rb8","Bb5","Rxb5","Qxb5","g4","Nf3+","Bxf3","exf3","gxf5","Qe2",
                  "d5","Kg8","h5","Kh7","e4","Nxe4","Nxe4","Qxe4","d6","cxd6","f6","gxf6","Rd2","Qe2","Rxe2","fxe2","Kf2","exf1=Q+",
                  "Kxf1","Kg7","Ke2","Kf7","Ke3","Ke6","Ke4","d5+"],
    },
    {
        "id": "morphys_immortal",
        "name": "Morphy's Immortal",
        "white": "Louis Paulsen",
        "black": "Paul Morphy",
        "year": 1857,
        "difficulty": 4,
        "info": ("The most famous game of Morphy's career. With 17...Qxf3!! he gives up his queen to tear "
                 "open the white king's shelter, then hunts it across the board with his bishops and rooks. "
                 "Paulsen actually resigned at move 28, but the forced finish, ending in checkmate, is so "
                 "famous it's always shown played out to the final move."),
        "moves": ["e4","e5","Nf3","Nc6","Nc3","Nf6","Bb5","Bc5","O-O","O-O","Nxe5","Re8","Nxc6","dxc6","Bc4","b5",
                  "Be2","Nxe4","Nxe4","Rxe4","Bf3","Re6","c3","Qd3","b4","Bb6","a4","bxa4","Qxa4","Bd7","Ra2","Rae8",
                  "Qa6","Qxf3","gxf3","Rg6+","Kh1","Bh3","Rd1","Bg2+","Kg1","Bxf3+","Kf1","Bg2+","Kg1","Bh3+","Kh1","Bxf2",
                  "Qf1","Bxf1","Rxf1","Re2","Ra1","Rh6","d4","Be3","Bxe3","Rhxh2+","Kg1","Reg2#"],
    },
    {
        "id": "immortal_zugzwang",
        "name": "The Immortal Zugzwang Game",
        "white": "Friedrich Samisch",
        "black": "Aron Nimzowitsch",
        "year": 1923,
        "difficulty": 3,
        "info": ("A completely different kind of immortal: no sacrificial fireworks, just quiet positional "
                 "pressure until White's pieces are so tangled up that he has no good move left: "
                 "almost anything he plays loses material. Black's final move, the modest 25...h6, is often called "
                 "the most famous 'pass' in chess history."),
        "moves": ["d4","Nf6","c4","e6","Nf3","b6","g3","Bb7","Bg2","Be7","Nc3","O-O","O-O","d5","Ne5","c6",
                  "cxd5","cxd5","Bf4","a6","Rc1","b5","Qb3","Nc6","Nxc6","Bxc6","h3","Qd7","Kh2","Nh5","Bd2","f5",
                  "Qd1","b4","Nb1","Bb5","Rg1","Bd6","e4","fxe4","Qxh5","Rxf2","Qg5","Raf8","Kh1","R8f5","Qe3","Bd3",
                  "Rce1","h6"],
    },
    {
        "id": "botvinnik_capablanca",
        "name": "Botvinnik's Masterpiece",
        "white": "Mikhail Botvinnik",
        "black": "Jose Raul Capablanca",
        "year": 1938,
        "difficulty": 5,
        "info": ("Widely rated as one of the greatest games ever played, between a former and a future "
                 "World Champion. Botvinnik calculated a long-term combination more than ten moves deep, "
                 "and when it finally lands, Capablanca's king is dragged into a hopeless series of checks "
                 "with a new pawn queening right behind it, forcing resignation."),
        "moves": ["d4","Nf6","c4","e6","Nc3","Bb4","e3","d5","a3","Bxc3+","bxc3","c5","cxd5","exd5","Bd3","O-O",
                  "Ne2","b6","O-O","Ba6","Bxa6","Nxa6","Bb2","Qd7","a4","Rfe8","Qd3","c4","Qc2","Nb8","Rae1","Nc6",
                  "Ng3","Na5","f3","Nb3","e4","Qxa4","e5","Nd7","Qf2","g6","f4","f5","exf6","Nxf6","f5","Rxe1",
                  "Rxe1","Re8","Re6","Rxe6","fxe6","Kg7","Qf4","Qe8","Qe5","Qe7","Ba3","Qxa3","Nh5+","gxh5","Qg5+","Kf8",
                  "Qxf6+","Kg8","e7","Qc1+","Kf2","Qc2+","Kg3","Qd3+","Kh4","Qe4+","Kxh5","Qe2+","Kh4","Qe4+","g4","Qe1+",
                  "Kh5"],
    },
]
