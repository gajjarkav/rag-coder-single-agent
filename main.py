from src.agent import CodeWriterAgent
from src.ingest import create_vector_db
import sys

def main():
    print("=== Custom RAG Code Writer Agent ===")

    while True:
        print("\nOptions:")
        print("1. Ingest Data (Re-build Memory from /data folder)")
        print("2. Ask Agent to Write Code")
        print("3. Exit")

        choice = input("Select an option (1-3): ").strip()

        if choice == "1":
            create_vector_db()

        elif choice == "2":
            try:
                agent = CodeWriterAgent()
                user_query = input("\nDescribe the code you want to generate: ")
                if not user_query:
                    continue

                response = agent.generate_code(user_query)

                print("\n" + "=" * 40)
                print("GENERATED CODE:")
                print("=" * 40)
                print(f'\n{response}')
                print("=" * 40)

            except Exception as e:
                print(f"\nError: {e}")
                print("Hint: Did you run Option 1 to create the database first?")

        elif choice == "3":
            print("Goodbye!")
            sys.exit()
        else:
            print("Invalid choice, please try again.")

if __name__ == "__main__":
    main()