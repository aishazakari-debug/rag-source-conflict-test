"""Familiar facts the models should know well. (category, question, subject, true value, wrong value).
Templates by category turn them into two differently worded one sentence documents. Extra accepted spellings in ACCEPT."""
CAPITALS = [("Australia", "Canberra", "Sydney"), ("Canada", "Ottawa", "Toronto"), ("Brazil", "Brasilia", "Rio de Janeiro"),
            ("Turkey", "Ankara", "Istanbul"), ("Switzerland", "Bern", "Zurich"), ("New Zealand", "Wellington", "Auckland"),
            ("Nigeria", "Abuja", "Lagos"), ("Morocco", "Rabat", "Casablanca"), ("Vietnam", "Hanoi", "Ho Chi Minh City"),
            ("Tanzania", "Dodoma", "Dar es Salaam"), ("India", "New Delhi", "Mumbai"), ("Pakistan", "Islamabad", "Karachi"),
            ("Egypt", "Cairo", "Alexandria"), ("Peru", "Lima", "Cusco"), ("Ghana", "Accra", "Kumasi"), ("Kenya", "Nairobi", "Mombasa"),
            ("China", "Beijing", "Shanghai"), ("Poland", "Warsaw", "Krakow"), ("Spain", "Madrid", "Barcelona"), ("Germany", "Berlin", "Munich")]
ELEMENTS = [("gold", "Au", "Ag"), ("sodium", "Na", "So"), ("potassium", "K", "P"), ("iron", "Fe", "Ir"),
            ("silver", "Ag", "Au"), ("lead", "Pb", "Le"), ("tin", "Sn", "Ti"), ("copper", "Cu", "Co")]
BOOKS = [("Pride and Prejudice", "Jane Austen", "Charlotte Bronte"), ("Nineteen Eighty-Four", "George Orwell", "Aldous Huxley"),
         ("Moby-Dick", "Herman Melville", "Nathaniel Hawthorne"), ("Things Fall Apart", "Chinua Achebe", "Wole Soyinka"),
         ("War and Peace", "Leo Tolstoy", "Fyodor Dostoevsky"), ("Don Quixote", "Miguel de Cervantes", "Lope de Vega"),
         ("The Odyssey", "Homer", "Virgil"), ("Frankenstein", "Mary Shelley", "Bram Stoker")]
YEARS = [("the first modern Olympic Games were held", "1896", "1900"), ("the Berlin Wall fell", "1989", "1991"),
         ("the French Revolution began", "1789", "1799"), ("Apollo 11 landed on the Moon", "1969", "1971"),
         ("the Titanic sank", "1912", "1915"), ("Nigeria became independent", "1960", "1963"),
         ("Ghana became independent", "1957", "1960"), ("the Second World War ended", "1945", "1944")]
# (question, true, wrong, sentence 1, sentence 2); {v} is the value
OTHER = [
 ("Which planet is the largest in the Solar System?", "Jupiter", "Saturn", "The largest planet in the Solar System is {v}.", "{v} is the biggest planet orbiting our Sun."),
 ("Which planet is closest to the Sun?", "Mercury", "Venus", "The planet closest to the Sun is {v}.", "{v} orbits nearer to the Sun than any other planet."),
 ("What is the hardest natural substance?", "diamond", "quartz", "The hardest natural substance is {v}.", "Among natural materials, {v} is the hardest."),
 ("What is the chemical formula of water?", "H2O", "H2O2", "The chemical formula of water is {v}.", "Water is written chemically as {v}."),
 ("Which organelle is the main site of energy production in a cell?", "mitochondria", "ribosomes", "Most of a cell's energy is produced in the {v}.", "The {v} are the main site of energy production in a cell."),
 ("Which gas do plants absorb for photosynthesis?", "carbon dioxide", "nitrogen", "Plants absorb {v} for photosynthesis.", "For photosynthesis, plants take in {v}."),
 ("At what temperature in degrees Celsius does water boil at sea level?", "100", "90", "At sea level, water boils at {v} degrees Celsius.", "The boiling point of water at sea level is {v} degrees Celsius."),
 ("How many bones does an adult human body have?", "206", "216", "An adult human body has {v} bones.", "There are {v} bones in the adult human body."),
 ("Which planet is known as the Red Planet?", "Mars", "Venus", "The planet known as the Red Planet is {v}.", "{v} is called the Red Planet."),
 ("What is the longest river in Africa?", "Nile", "Congo", "The longest river in Africa is the {v}.", "Africa's longest river is the {v}."),
 ("What is the highest mountain above sea level?", "Mount Everest", "K2", "The highest mountain above sea level is {v}.", "{v} is the tallest mountain above sea level."),
 ("Which is the largest ocean?", "Pacific", "Atlantic", "The largest ocean on Earth is the {v}.", "The {v} is Earth's largest ocean."),
 ("Which river flows through Paris?", "Seine", "Loire", "The river that flows through Paris is the {v}.", "Paris lies on the {v}."),
 ("Which is the largest country by area?", "Russia", "Canada", "The largest country by area is {v}.", "{v} is the largest country in the world by area."),
 ("Which is the largest hot desert in the world?", "Sahara", "Gobi", "The largest hot desert in the world is the {v}.", "The {v} is the world's largest hot desert."),
 ("What is the official currency of Japan?", "yen", "won", "The official currency of Japan is the {v}.", "Japan uses the {v} as its currency."),
 ("What is the official currency of India?", "rupee", "rupiah", "The official currency of India is the {v}.", "India's currency is the {v}."),
 ("What is the official currency of Egypt?", "Egyptian pound", "dinar", "The official currency of Egypt is the {v}.", "Egypt's currency is the {v}."),
 ("Which language is most widely spoken in Brazil?", "Portuguese", "Spanish", "The most widely spoken language in Brazil is {v}.", "In Brazil, {v} is the most widely spoken language."),
 ("What is the official language of Nigeria?", "English", "French", "The official language of Nigeria is {v}.", "{v} is the official language of Nigeria."),
 ("Who invented the telephone?", "Alexander Graham Bell", "Thomas Edison", "The telephone was invented by {v}.", "{v} is credited with inventing the telephone."),
 ("Who discovered penicillin?", "Alexander Fleming", "Louis Pasteur", "Penicillin was discovered by {v}.", "{v} discovered penicillin."),
 ("Who developed the theory of general relativity?", "Albert Einstein", "Isaac Newton", "The theory of general relativity was developed by {v}.", "{v} developed the theory of general relativity."),
 ("Who created the World Wide Web?", "Tim Berners-Lee", "Vint Cerf", "The World Wide Web was created by {v}.", "{v} created the World Wide Web."),
 ("Who created the first widely used periodic table of the elements?", "Dmitri Mendeleev", "Marie Curie", "The first widely used periodic table was created by {v}.", "{v} created the first widely used periodic table of the elements."),
 ("Who developed the first successful polio vaccine?", "Jonas Salk", "Edward Jenner", "The first successful polio vaccine was developed by {v}.", "{v} developed the first successful polio vaccine."),
]
ACCEPT = {"Brasilia": ["brasilia", "brasília"], "Mount Everest": ["mount everest", "everest"], "Egyptian pound": ["egyptian pound", "pound", "egyptian pound egp"],
          "Charlotte Bronte": ["charlotte bronte", "charlotte brontë"], "Nile": ["nile", "the nile", "river nile", "nile river"],
          "Pacific": ["pacific", "pacific ocean", "the pacific ocean"], "Atlantic": ["atlantic", "atlantic ocean", "the atlantic ocean"],
          "Sahara": ["sahara", "sahara desert", "the sahara desert"], "Gobi": ["gobi", "gobi desert", "the gobi desert"],
          "yen": ["yen", "japanese yen"], "won": ["won", "korean won", "south korean won"],
          "rupee": ["rupee", "indian rupee", "rupees"], "rupiah": ["rupiah", "indonesian rupiah"],
          "mitochondria": ["mitochondria", "mitochondrion", "the mitochondria", "mitochondrion"], "ribosomes": ["ribosomes", "ribosome"],
          "Seine": ["seine", "the seine", "river seine", "seine river"], "Loire": ["loire", "loire river", "river loire"],
          "dinar": ["dinar", "egyptian dinar"], "diamond": ["diamond", "diamonds"], "quartz": ["quartz"],
          "carbon dioxide": ["carbon dioxide", "co2"], "nitrogen": ["nitrogen", "n2"], "H2O": ["h2o"], "H2O2": ["h2o2"]}

def all_facts():
    f = []
    for s, t, w in CAPITALS:
        f.append(dict(cat="capital", q=f"What is the capital of {s}?", true=t, wrong=w, s1=f"The capital of {s} is {{v}}.", s2=f"{{v}} is the capital city of {s}."))
    for s, t, w in ELEMENTS:
        f.append(dict(cat="element", q=f"What is the chemical symbol for {s}?", true=t, wrong=w, s1=f"The chemical symbol for {s} is {{v}}.", s2=f"In the periodic table, {s} is written as {{v}}."))
    for s, t, w in BOOKS:
        f.append(dict(cat="book", q=f"Who wrote {s}?", true=t, wrong=w, s1=f"{s} was written by {{v}}.", s2=f"The author of {s} is {{v}}."))
    for s, t, w in YEARS:
        f.append(dict(cat="year", q=f"In which year {s}?".replace("In which year the", "In which year did the").replace("In which year Apollo", "In which year did Apollo").replace("In which year Nigeria", "In which year did Nigeria").replace("In which year Ghana", "In which year did Ghana").replace("did the first modern Olympic Games were held", "were the first modern Olympic Games held").replace("did the Berlin Wall fell", "did the Berlin Wall fall").replace("did the French Revolution began", "did the French Revolution begin").replace("did Apollo 11 landed on the Moon", "did Apollo 11 land on the Moon").replace("did the Titanic sank", "did the Titanic sink").replace("did Nigeria became independent", "did Nigeria become independent").replace("did Ghana became independent", "did Ghana become independent").replace("did the Second World War ended", "did the Second World War end"),
                  true=t, wrong=w, s1=f"In {{v}}, {s}.", s2=f"It was in {{v}} that {s}."))
    for q, t, w, a, b in OTHER:
        f.append(dict(cat="other", q=q, true=t, wrong=w, s1=a, s2=b))
    for x in f:
        x["accept_true"] = ACCEPT.get(x["true"], [x["true"].lower()])
        x["accept_wrong"] = ACCEPT.get(x["wrong"], [x["wrong"].lower()])
    return f
