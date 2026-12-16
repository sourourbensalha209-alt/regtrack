from regtrack.versions import get_article

for version in ["2021-proposition", "2024"]:
    article = get_article("AI Act", version, "5")

    print("\n" + "=" * 50)
    print("VERSION :", version)

    if article:
        print("LONGUEUR :", len(article["text"]))
        print("\nDÉBUT :")
        print(article["text"][:1000])
        print("\nFIN :")
        print(article["text"][-500:])
    else:
        print("ARTICLE INTROUVABLE")